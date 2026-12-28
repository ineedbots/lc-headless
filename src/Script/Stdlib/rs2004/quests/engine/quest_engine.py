"""The quest engine, a Task: rs2b0t's api/ai/quests/engine/QuestEngine.ts (MIT, see thirdparty/rs2b0t), and its
docs/reference/quest-engine.md.

Each pass it reads the quest list, picks the first picked quest that's READY, banks the pack to nothing before a quest
starts, provisions it bank-first, asks its module for a step, runs it, and watches for progress. A quest that makes
none is parked, and one parked three times is given up for the session. A finished quest walks back to a bank.

The host is the bot driving it, and has log(m), verbose(), food_item(), picked_ids(), skip_pending(), consume_skip(),
consume_death(), note_state(rows, running_id, step_desc, no_progress, parked) and finish(reason)."""

import time

from rs2004 import execution
from rs2004.bank import bank
from rs2004.bot import Task
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog, modals
from rs2004.execution import event_signal
from rs2004.game import game, skills
from rs2004.geometry import Tile
from rs2004.items import equipment, inventory
from rs2004.messages import game_messages
from rs2004.quests.data import QUESTS
from rs2004.quests.engine.banked_draw import BANKED_DRAW_CAP, BANKED_DRAW_KIT, draw_banked_quest_items
from rs2004.quests.engine.escape_kit import ESCAPE_DRAWS, escape_draw
from rs2004.quests.engine.near_deaths import NearDeathLedger
from rs2004.quests.engine.incidents import QuestIncidents
from rs2004.quests.engine.room import RoomNotes, UNBANKABLE_IDS
from rs2004.quests.engine.stranded import StrandLedger, pocket_quests
from rs2004.quests.defs import QUEST_DEFS, def_by_id
from rs2004.quests.eligibility import evaluate
from rs2004.quests.engine.provisioning import COIN_FLOAT, coin_float_plan, spillover_step, float_draw_plan, plan_provisioning
from rs2004.quests.engine.provisioning import food_redraw_plan, should_freshen_pack
from rs2004.quests.engine.rest import take_rest
from rs2004.quests.engine.queue import QueueRow, next_quest, next_to_prepare, queue_rows
from rs2004.quests.engine.trace import FAIL_WARN, StepTracker, format_duration, format_tile, inv_delta
from rs2004.quests.engine.preparation_policy import quest_preparation_request
from rs2004.quests.engine.recovery import QuestBankReset
from rs2004.quests.engine.retaliation import prepare_quest_retaliation
from rs2004.quests.engine.types import QuestSnapshot, quest_step
from rs2004.quests.engine.watchdog import NO_PROGRESS_PARK, NO_PROGRESS_WARN, ProgressWatchdog, progress_signature
from rs2004.quests.exec.steps import execute_step, run_maybe
from rs2004.quests.prayer import PRAYER_POTION, prayer_upkeep
from rs2004.quests.types import BankInventorySnapshot, PlayerState
from rs2004.tabs import quests

__all__ = ['PROVISION_BANK', 'COIN_FLOAT', 'describe_step', 'QuestEngine']

PARK_GIVE_UP = 3

WAIT_PARK = 15
COMBAT_STALL_MS = 60000

# Walks back to a bank to try before leaving the character where it finished.
RETREAT_GIVE_UP = 4

# Bank trips to try emptying the pack before a quest starts on whatever it's carrying.
FRESH_GIVE_UP = 3

PROVISION_BANK = Tile(3093, 3243, 0)

# Main-modal roots the engine mustn't close: Harold's dice in Death Plateau (death_dice), and the combination in the
# IOU's handwriting (messagescroll_handwriting). Ids from content/pack/interface.pack.
INTERACTIVE_QUEST_MAIN = set([6675, 8119])


def _now_ms():
    return time.time() * 1000


def bank_for(module):
    """None for 'nearest', which lets the step work it out from where the bot stands."""
    if module.bank == 'nearest':
        return None
    return module.bank if module.bank is not None else PROVISION_BANK


def advances_world(step):
    return step.kind != 'wait' and step.kind != 'done'


def describe_step(step):
    kind = step.kind
    if kind == 'fight':
        return 'fight ' + step.npc
    if kind == 'talk':
        return f'talk to {step.stop.npc}'
    if kind == 'grab_ground':
        return f'grab {step.item}'
    if kind == 'pick_loc' or kind == 'interact_loc':
        return f'{step.op} {step.loc}'
    if kind == 'use_on':
        return f'use {step.item} on {step.target}'
    if kind == 'equip':
        return f'equip {step.item}'
    if kind == 'scan_bank':
        return 'check the bank'
    if kind == 'withdraw':
        return 'withdraw ' + ', '.join([f"{i.get('name')}×{i.get('qty')}" for i in step.items])
    if kind == 'deposit':
        # Family Crest banks its coin float mid-quest, so this isn't always previous-quest spillover.
        return f'bank all but {len(step.keep)} kept item type(s)'
    if kind == 'mine_rock':
        return f'mine {step.item}'
    if kind == 'buy':
        return f'buy {step.qty}× {step.item} from {step.shop.npc}'
    if kind == 'custom':
        return step.name
    if kind == 'wait':
        return step.reason
    return 'done'


def _counts_by_name(items):
    out = {}
    for it in items:
        if it.name:
            key = it.name.lower()
            out[key] = out.get(key, 0) + it.count
    return out


def _counts_by_id(items):
    out = {}
    for it in items:
        out[it.id] = out.get(it.id, 0) + it.count
    return out


class _SubLog:
    """A step's log: in verbose mode every line, else each distinct line once per announced step."""

    def __init__(self, engine, verbose):
        self.engine = engine
        self.verbose = verbose
        self.dialogue = None
        self.trade = None

    def __call__(self, m):
        if m.startswith('Trade timed out: '):
            self.trade = m[:240]
        if 'no preferred option in [' in m.lower():
            self.dialogue = m.strip()[:600]
        # Verbose keeps the repeats: a sub-log that fires once per rock is the record of a mining leg.
        if self.verbose:
            self.engine.host.log(f'  {m}')
            return
        if m not in self.engine._step_sub_log:
            self.engine.host.log(f'  {m}')
            self.engine._step_sub_log.add(m)


class QuestEngine(Task):
    def __init__(self, host, previous_quest=None):
        self._previous_quest = previous_quest
        self._session_start = True
        self._visited_travel_areas = set()
        Task.__init__(self, label='quest engine')
        self.host = host
        self._incidents = QuestIncidents(host)
        self._near_deaths = NearDeathLedger()
        self._strands = StrandLedger()
        self._room_notes = RoomNotes()
        self._escape_draws = {}
        self._banked_draws = {}
        self._failed_draws = set()
        self._order = [d.record.id for d in QUEST_DEFS]
        self._records = [d.record for d in QUEST_DEFS]
        self._watchdog = ProgressWatchdog()
        self._failed_watchdog = ProgressWatchdog()
        self._pending_failure = None
        self._no_progress_count = 0
        self._combat_idle_since = None
        self._combat_xp = 0
        self._parked = set()
        self._park_counts = {}
        self._parked_reasons = {}
        self._provisioned = set()
        self._retreated = set()
        self._retreat_tries = {}
        self._recovery_tries = {}
        self._deposited = set()
        self._freshened = set()
        self._freshen_tries = {}
        self._food_drawn = set()
        self._food_redrawn = set()
        self._potions_drawn = set()
        self._coins_drawn = set()
        self._blocked = {}
        # Modules that have already given their warn_readiness.
        self._readiness_warned = set()
        self._last_bank_counts = {}
        self._last_bank_id_counts = {}
        self._bank_known = False
        self.running_id = None
        self._wait_key = ''
        self._wait_count = 0
        self._last_step_logged = ''
        self._step_sub_log = set()
        self._tracker = StepTracker()
        self._tick = 0
        self._fail_streak = 0
        self._prepared = set()
        self._death_counts = {}
        self._restart_counts = {}
        self._recovery = None
        self._preparation = None
        self._coordination = {}
        self._progress_key = ''
        self._progress_at = 0
        self._partner_progress = ''
        self._partner_progress_at = 0

    def _automatic_recovery(self):
        hook = getattr(self.host, 'automatic_recovery', None)
        return hook is not None and hook()

    def _consume_restart(self):
        hook = getattr(self.host, 'consume_restart', None)
        return hook is not None and hook()

    def _log(self, m):
        self.host.log(f'  {m}')

    def validate(self):
        return not chat_dialog.can_continue() and game.tile() is not None

    def execute(self):
        try:
            yield from self._tick_quest()
        except Exception as error:
            if self.running_id and getattr(error, 'name', '') != 'ScriptAborted':
                self._report(self.running_id, 'quest execution threw an exception: ' + str(error), 'blocked')
            raise error

    def _tick_quest(self):
        # Death participates in the event signal, so it's consumed before the signal is checked.
        recovered = yield from self._recover_death_if_pending()
        if recovered:
            return
        if self._preparation is not None:
            yield from self._run_preparation()
            return
        if self._recovery is not None:
            yield from self._run_recovery()
            return
        if self._consume_restart() and self.running_id is not None:
            self._begin_recovery(self.running_id, 'restart requested', True)
            yield from self._run_recovery()
            return
        # Skip is applied before the random-event yield, so a mid-walk interrupt lands on the next quest instead of
        # spinning on event_signal.pending().
        skip_early = self.host.skip_pending()
        if not skip_early and event_signal.pending():
            yield from execution.delay_ticks(1)
            return
        # Bank-aware steps leave the bank open so this task can read it before the interface closes.
        if not skip_early and bank.is_open():
            yield from bank.wait_ready(3000)
            self._refresh_bank_counts()
            yield from modals.close()
            return
        # Why: quest-complete scrolls and similar leftovers sit on main and block the next decide() tick.
        # Why: interactive quest UIs also use main and must stay open (the Death Plateau dice and the combination
        # handwriting were being killed mid-step).
        main_modal = modals.main()
        if (not skip_early and main_modal != -1 and not bank.is_open() and not chat_dialog.is_make_menu()
                and not chat_dialog.is_main_make_panel() and main_modal not in INTERACTIVE_QUEST_MAIN):
            closed = yield from modals.close()
            if closed:
                self.host.log('closed a leftover main modal (quest-complete scroll)')
                return

        picked = self.host.picked_ids()
        self._refresh_bank_counts()
        player = self._read_player_state()
        item_snap = self._read_item_snapshot()
        elig = {}
        for r in self._records:
            elig[r.id] = evaluate(r, player, item_snap, quests.status(r.name))

        skip = self.host.consume_skip()
        if skip and self.running_id is not None:
            if self._automatic_recovery():
                self._recovery = Record({'id': self.running_id, 'mode': 'bank', 'reset': QuestBankReset(self.host.food_item()), 'tries': 0, 'skip': True})
                yield from self._run_recovery()
                return
            self._apply_user_skip(self.running_id, elig)

        recovered_area = yield from self._recover_area(picked, elig)
        if recovered_area:
            return
        if self.running_id is None:
            selectable = set([id for id in picked if id not in self._blocked and not self._near_deaths.held(id, _now_ms())])
            owner = None
            tile = game.tile()
            if tile and self._strands.held(tile, _now_ms()):
                inside_ids = pocket_quests([d.module() for d in QUEST_DEFS if d.record.id in selectable], tile)
                selectable = set([id for id in selectable if id in inside_ids])
            for candidate in QUEST_DEFS:
                if quests.status(candidate.record.name) != 'in_progress':
                    continue
                inside = candidate.module().resume_at
                if tile is not None and inside is not None and inside(tile):
                    owner = candidate.record.id
                    break
            if owner is not None:
                if owner not in selectable or elig[owner].status != 'READY':
                    self.host.finish(f'{owner}: cannot switch quests from this area; owning quest is not selected or ready')
                    return
                self.running_id = owner
            else:
                if self._choose_session_quest(selectable, elig, picked):
                    return
                if self.running_id is None:
                    self.running_id = next_quest(self._order, selectable, elig, self._parked)
                if self.running_id is None and callable(getattr(self.host, 'prepare', None)):
                    records = {r.id: r for r in self._records}

                    def can_prepare(id):
                        candidate = records[id]
                        req = candidate.requirements
                        return id in selectable and elig[id].status != 'DONE' and quests.status(candidate.name) != 'unknown' and player.quest_points >= (req.min_quest_points or 0) and all([q in player.completed_quests for q in (req.quests or [])])

                    self.running_id = next_to_prepare(self._order, lambda id: records.get(id), player, can_prepare)
        rows = self._apply_blocked(queue_rows(self._order, picked, elig, self._parked, self.running_id))

        if self.running_id is None:
            self.host.note_state(rows, None, 'queue drained', self._no_progress_count, len(self._parked))
            for r in rows:
                why = ' — ' + '; '.join(r.reasons) if len(r.reasons) > 0 else ''
                self.host.log(f'  {r.name}: {r.status}{why}')
            self.host.finish('quest queue drained — nothing left to run (per-quest status logged above)')
            return

        id = self.running_id
        module = def_by_id(id)
        if module is None:
            self.host.log(f"ERROR: no module for '{id}' — blocking")
            self._block(id, ['internal: no module'])
            self.running_id = None
            return
        if id not in self._readiness_warned:
            self._readiness_warned.add(id)
            if module.on_start is not None:
                module.on_start()
            note = module.warn_readiness() if module.warn_readiness is not None else None
            if note:
                self.host.log(f'{module.record.name}: {note}')
        stage, progress = yield from self._read_stage(module)
        snap = self._build_snapshot(module, stage, progress)
        self._coordination[id] = Record({'stage': stage})
        if snap.journal == 'unknown':
            self.host.note_state(rows, id, 'waiting for quest journal', 0, len(self._parked))
            return
        self._incidents.observe(id, snap)
        inside_resume = snap.tile is not None and module.resume_at is not None and module.resume_at(snap.tile)
        if self._session_start and snap.journal == 'in_progress' and not self._at_bank(snap.tile):
            self._prepared.add(id)
            self._deposited.add(id)
            self._provisioned.add(id)
            self.host.log(f'{module.record.name}: resuming from the journal with the current pack')
        self._session_start = False
        preparing = False
        if not inside_resume:
            preparing = yield from self._prepare_candidate(id, module, snap)
        if preparing:
            return
        combat_active = self._combat_advancing(snap)

        if self._confirm_failure(id, module, snap, combat_active):
            return

        # Why: a fight shaped as a step returns here every pass, so this is the only place its prayer can be held.
        # Why: the server runs one op per tick, so a pass that prays yields instead of also swinging.
        prayed = yield from prayer_upkeep()
        if prayed:
            return

        # A resumed quest must escape its sealed area before generic banking can run.
        freshened = False
        if not inside_resume:
            freshened = yield from self._freshen_pack(module, id, snap, rows)
        if freshened:
            return

        if not inside_resume:
            prepared = yield from self._prepare_resume(module, id, snap, rows)
            if prepared:
                return

        if module.owns_inventory:
            # Some quests have one-way, bankless areas, so their stage oracle runs before any generic spillover banking
            # or provisioning on the mainland.
            self._deposited.add(id)
            self._provisioned.add(id)

        if snap.journal == 'complete':
            # Why: quests end in lairs, the wilderness and dungeons, and a bot left standing there dies there.
            # Why: the job is done when the character is standing at a bank.
            if id not in self._retreated:
                retreated = yield from self._retreat_to_bank(module, id, rows)
                if not retreated:
                    return
            self.host.log(f'{module.record.name} COMPLETE — {quests.points()} QP')
            self._parked.discard(id)
            self._clear_draws(id)
            for table in [self._parked_reasons, self._park_counts, self._freshen_tries, self._blocked]:
                if id in table:
                    del table[id]
            for latch in [self._provisioned, self._deposited, self._freshened, self._food_drawn, self._food_redrawn, self._potions_drawn, self._coins_drawn]:
                latch.discard(id)
            self._reset_watchdog()
            self.running_id = None
            done = self._apply_blocked(queue_rows(self._order, picked, elig, self._parked, None))
            self.host.note_state(done, None, f'{module.record.name} complete', 0, len(self._parked))
            return

        step = None
        if id not in self._deposited and not inside_resume:
            food_name = self.host.food_item()
            tools = module.tools() if callable(module.tools) else module.tools
            keep = [i.name.lower() for i in module.record.items] + [t.lower() for t in (tools or [])]
            if food_name:
                keep.append(food_name.lower())
            spillover = spillover_step(snap, keep)
            if spillover is None:
                self._deposited.add(id)
            else:
                self.host.note_state(rows, id, 'banking spillover', self._no_progress_count, len(self._parked))
                banked = yield from execute_step(self._with_field(self._with_field(spillover, 'bank', bank_for(module)), 'leave_open', True), module.hops or [], self._log)
                if banked:
                    self._deposited.add(id)
                else:
                    tries = self._freshen_tries.get(id, 0) + 1
                    self._freshen_tries[id] = tries
                    if tries >= FRESH_GIVE_UP:
                        self._block(id, ['could not prepare inventory: bank unreachable or deposit refused'])
                        self.running_id = None
                yield from bank.wait_ready(3000)
                self._refresh_bank_counts()
                yield from modals.close_if_open()
                return
        if id not in self._provisioned and not inside_resume:
            step = self._provision_step(module, id, snap, picked, elig)
            if step is None:
                return
        else:
            step = module.decide(snap)

        step = self._prepare_draw(module, id, snap, step)
        if not inside_resume:
            prepared = yield from self._prepare_resume(module, id, snap, rows, step)
            if prepared:
                return
        if step.kind == 'wait' and (step.prepare_food or step.prepare_items) and callable(getattr(self.host, 'prepare', None)):
            self._preparation = Record({'id': id, 'request': Record({'food': step.prepare_food}),
                                        'stage_items': step.prepare_items, 'progress': snap.progress,
                                        'reset': QuestBankReset(self.host.food_item()), 'phase': 'bank', 'tries': 0})
            yield from self._run_preparation()
            return
        partner_waiting = self._monitor_progress(id, step, snap, combat_active)
        if partner_waiting is None:
            return
        step_desc = describe_step(step)
        self._incidents.steps[id] = step_desc
        self.host.note_state(rows, id, step_desc, self._no_progress_count, len(self._parked))

        verbose = self.host.verbose()
        announce = self._announce_step(id, module, snap, step, step_desc, verbose)

        if step.kind == 'wait' and not partner_waiting:
            key = f'{id}|{step.reason}'
            self._wait_count = self._wait_count + 1 if key == self._wait_key else 1
            self._wait_key = key
            if self._wait_count >= WAIT_PARK:
                if self._begin_recovery(id, 'waiting: ' + step.reason):
                    return
                self.host.log(f"{module.record.name} waiting on '{step.reason}' with no way to resolve it — parking")
                self._parked_reasons[id] = [f'waiting: {step.reason}']
                if self._begin_recovery(id, 'no progress after failed step'):
                    return
                self._park_or_give_up(id, module.record.name)
                self._reset_watchdog()
                self.running_id = None
                self._wait_key = ''
                self._wait_count = 0
                return
        else:
            self._wait_key = ''
            self._wait_count = 0

        run_step = step
        if step.kind == 'withdraw' or step.kind == 'deposit':
            run_step = self._with_field(step, 'leave_open', True)
        started_at = _now_ms()
        ready = yield from prepare_quest_retaliation(module, snap)
        ok = False
        if ready:
            ok = yield from self._execute_traced(id, run_step, module.hops or [], verbose, started_at)
        self._note_draw(id, step, ok, snap)
        took = _now_ms() - started_at

        # A death overrides a retreat reported by the same fight.
        recovered = yield from self._recover_death_if_pending()
        if ready and step.kind == 'fight' and self._fight_ended(id, module, step_desc, recovered):
            return
        if recovered:
            return

        if announce or not ok:
            after = self._build_snapshot(module, stage, progress)
            self.host.log(f"  → {'ok' if ok else 'FAILED'} in {format_duration(took)} · {inv_delta(snap.inv, after.inv)}")
            if not ok and module.observe is not None:
                for line in module.observe(after, step):
                    self.host.log(f'  {line}')

        if ok:
            self._fail_streak = 0
            if not self._journal_wait(step, snap, module, partner_waiting):
                self._failed_watchdog.reset()
        else:
            self._fail_streak += 1
            if self._fail_streak % FAIL_WARN == 0:
                self.host.log(f"WARN: '{step_desc}' has failed {self._fail_streak}x in a row over {format_duration(self._tracker.elapsed(_now_ms()))}")

        if bank.is_open():
            yield from bank.wait_ready(3000)
            self._refresh_bank_counts()
            yield from modals.close()

        if advances_world(step) and not partner_waiting:
            after = self._build_snapshot(module, stage, progress)
            signature = progress_signature(after)
            combat_active = self._combat_advancing(after)
            if combat_active:
                self._watchdog.reset()
                self._failed_watchdog.reset()
            if combat_active:
                count = 0
            elif ok:
                count = self._watchdog.note(signature)
            else:
                count = self._failed_watchdog.note_failure(progress_signature(snap), signature)
            self._no_progress_count = count
            if count == NO_PROGRESS_WARN:
                self.host.log(f'WARN: {count} steps with no progress on {module.record.name} — check the decide()/prefer lists')
            elif count >= NO_PROGRESS_PARK and not ok and (module.read_progress is not None or module.read_stage is not None):
                # Why: journal oracles can open and close modals; confirm on the next normal read, not with an extra
                # post-step action.
                self._pending_failure = Record({'signature': signature, 'stage': stage, 'step': step_desc})
            elif count >= NO_PROGRESS_PARK:
                self.host.log(f'no progress after {count} steps on {module.record.name}')
                if self._begin_recovery(id, 'no progress after failed step'):
                    return
                self._park_or_give_up(id, module.record.name)
                self._reset_watchdog()
                self.running_id = None

        self._refresh_bank_counts()
        yield from execution.delay_ticks(1)

    def _fight_ended(self, id, module, desc, died):
        from rs2004.quests.exec.fight import take_lost_fight
        lost = take_lost_fight()
        if died or lost:
            self._note_near_death(id, module, desc, 'died in the fight' if died else lost)
            return self._near_deaths.held(id, _now_ms())
        return False

    def _prepare_draw(self, module, id, snap, step):
        if module.food and getattr(module, 'food_again', None) and self._bank_known:
            food = self.host.food_item()
            if food:
                key = food.lower()
                qty = food_redraw_plan(snap.inv.get(key, 0), self._last_bank_counts.get(key, 0), module.food,
                                       id in self._food_drawn, id in self._food_redrawn, module.food_again(snap))
                if qty > 0:
                    return quest_step('withdraw', redraw=food, items=[{'name': food, 'qty': qty}], bank=bank_for(module))

        if getattr(module, 'tool_ids', None) and id not in self._failed_draws:
            drawn = self._banked_draws.get(id, {})
            food = self.host.food_item()
            draw = draw_banked_quest_items(module, snap, step, lambda item: drawn.get(item, 0) >= BANKED_DRAW_CAP,
                                           [food] if food else [])
            if draw:
                step = self._with_field(draw, 'bank', bank_for(module))
        if step.kind == 'deposit' and getattr(step, 'room', None) is not None:
            repeated = self._room_notes.repeat(step, snap.inv_ids or {})
            if repeated:
                step = quest_step('wait', reason=repeated)
        if step.kind == 'fight' and self._escape_draws.get(id, 0) < ESCAPE_DRAWS:
            jewel = escape_draw(snap, step, bank_for(module))
            if jewel:
                self._escape_draws[id] = self._escape_draws.get(id, 0) + 1
                step = jewel
        return step

    def _note_draw(self, id, step, ok, snap):
        if step.kind == 'deposit' and getattr(step, 'room', None) is not None:
            items = inventory.items()
            why = self._room_notes.note(step, inventory.free(), _counts_by_id(items), _counts_by_name(items))
            if why:
                self._log(why)
        if step.kind == 'withdraw' and getattr(step, 'kit', None) == BANKED_DRAW_KIT:
            if ok:
                drawn = self._banked_draws.get(id, {})
                for line in step.items:
                    drawn[line.id] = drawn.get(line.id, 0) + 1
                self._banked_draws[id] = drawn
            else:
                self._failed_draws.add(id)
        redraw = getattr(step, 'redraw', None)
        if redraw and (ok or inventory.count(redraw) > snap.inv.get(redraw.lower(), 0)):
            self._food_redrawn.add(id)

    @staticmethod
    def _with_field(step, key, value):
        """A copy of the step with one field set."""
        fields = {}
        for k in step.keys():
            fields[k] = getattr(step, k)
        fields[key] = value
        return Record(fields)

    def _read_stage(self, module):
        """(stage, progress) from the module's oracle, either of them None. Use with yield from."""
        progress = None
        if module.read_progress is not None:
            progress = yield from run_maybe(module.read_progress())
        if progress is not None:
            return progress.stage, progress
        stage = None
        if module.read_stage is not None:
            stage = yield from run_maybe(module.read_stage())
        return stage, None

    def _provision_step(self, module, id, snap, picked, elig):
        """The provisioning block's step, or None when it parked or blocked the quest this pass."""
        # Why: a quest restarted mid-way may be wearing what it provisioned, Black Knights' Fortress its disguise, and
        # counting the pack alone read the worn pieces as missing and gave the quest up; rs2b0t counts the pack alone.
        held = {name: snap.inv[name] for name in snap.inv}
        for name in snap.worn:
            held[name] = held.get(name, 0) + 1
        requirements = [] if snap.journal == 'in_progress' and callable(getattr(self.host, 'prepare', None)) else module.record.items
        plan = plan_provisioning(requirements, held, self._last_bank_counts)
        # Why: restoring the float after every purchase made a 10gp gate emit withdraw Coins every tick while egg,
        # milk and flour were outstanding.
        coin_target = module.coin_float if module.coin_float is not None else COIN_FLOAT
        coin_plan = coin_float_plan(snap.inv.get('coins', 0), self._last_bank_counts.get('coins', 0), coin_target, id in self._coins_drawn)
        extras = []
        if coin_plan['drawn']:
            self._coins_drawn.add(id)
        elif coin_plan['qty'] > 0:
            extras.append({'name': 'Coins', 'qty': coin_plan['qty']})
        food_item = self.host.food_item()
        # Only withdraw food once the bank is known; a guessed shortfall forces a failed booth trip and can scramble a
        # full pack.
        food_ready = module.food_ready(snap) if module.food_ready is not None else True
        if module.food and food_item and self._bank_known and food_ready:
            key = food_item.lower()
            food_plan = float_draw_plan(snap.inv.get(key, 0), self._last_bank_counts.get(key, 0), module.food, id in self._food_drawn)
            if food_plan['drawn']:
                self._food_drawn.add(id)
            elif food_plan['qty'] > 0:
                extras.append({'name': food_item, 'qty': food_plan['qty']})
        potions = module.pray.potions if module.pray is not None else None
        if potions and self._bank_known:
            key = PRAYER_POTION.lower()
            potion_plan = float_draw_plan(snap.inv.get(key, 0), self._last_bank_counts.get(key, 0), potions, id in self._potions_drawn)
            if potion_plan['drawn']:
                self._potions_drawn.add(id)
            elif potion_plan['qty'] > 0:
                extras.append({'name': PRAYER_POTION, 'qty': potion_plan['qty']})
        food_short = (food_ready and food_item and module.food and id not in self._food_drawn
                      and snap.inv.get(food_item.lower(), 0) < module.food)
        potions_short = potions and id not in self._potions_drawn and snap.inv.get(PRAYER_POTION.lower(), 0) < potions
        needs_bank_snapshot = len(plan.blocked) > 0 or len(plan.gather) > 0 or not coin_plan['drawn'] or food_short or potions_short
        if not self._bank_known and needs_bank_snapshot:
            return quest_step('scan_bank', bank=bank_for(module))
        if len(plan.blocked) > 0 and len(plan.withdraw) == 0:
            name = module.record.name
            self.host.log(f"{name} short on items: {', '.join(plan.blocked)} — parking")
            self._parked_reasons[id] = [f'missing: {b}' for b in plan.blocked]
            self._park_or_give_up(id, name)
            self._reset_watchdog()
            self.running_id = None
            blk = self._apply_blocked(queue_rows(self._order, picked, elig, self._parked, None))
            self.host.note_state(blk, None, f"parked: {', '.join(plan.blocked)}", self._no_progress_count, len(self._parked))
            return None
        if len(plan.withdraw) > 0 or len(extras) > 0:
            return quest_step('withdraw', items=plan.withdraw + extras, bank=bank_for(module))
        if plan.satisfied:
            # Why: with food held back the quest isn't provisioned yet, and closing the block here would retire it for
            # the run.
            if food_ready:
                self._provisioned.add(id)
            return module.decide(snap)
        want = plan.gather[0]
        gather_fn = module.gather.get(want['name'].lower()) if module.gather is not None else None
        if gather_fn is None:
            self.host.log(f"ERROR: {module.record.name} needs '{want['name']}' but has no gather fn (def bug)")
            self._block(id, [f"def bug: no gather for {want['name']}"])
            self.running_id = None
            bug = self._apply_blocked(queue_rows(self._order, picked, elig, self._parked, None))
            self.host.note_state(bug, None, f"def bug: no gather for {want['name']}", self._no_progress_count, len(self._parked))
            return None
        return gather_fn(snap, want['need'])

    def _recover_death_if_pending(self):
        """True when a death was consumed this pass. Use with yield from."""
        death = self.host.consume_death()
        if not death:
            return False
        if self.running_id is None:
            self.host.log('died before a quest step was active — restarting quest selection')
            self._forget_step()
            return True
        dead_id = self.running_id
        if isinstance(death, Record):
            self._report(dead_id, 'died during quest preparation', step=death.preparation_step)
        else:
            self._report(dead_id, 'died during quest')
        dead_module = def_by_id(dead_id)
        self._clear_draws(dead_id)
        if self._automatic_recovery():
            deaths = self._death_counts.get(dead_id, 0) + 1
            self._death_counts[dead_id] = deaths
            stop = getattr(self.host, 'stop_preparation', None)
            if stop is not None:
                stop()
            if self._recovery is not None and self._recovery.reset.pending:
                self.host.finish('died while restoring the quest loadout; check the bank before restarting')
                return True
            self._recovery = None
            if self._preparation is not None:
                self._preparation.phase = 'restore'
                self._preparation.retry = True
                if deaths >= 3:
                    self._preparation.error = '3 deaths during quest preparation'
            elif deaths >= 3:
                self._block(dead_id, ['3 deaths during this quest; aborting for this session'])
                self.running_id = None
                return True
            self._prepared.discard(dead_id)
            if dead_module.on_start is not None:
                dead_module.on_start()
        name = dead_module.record.name if dead_module is not None else dead_id
        self.host.log(f'died during {name} — re-provisioning and resuming')
        chat = game_messages.recent(10)
        if len(chat) > 0:
            self.host.log('  chat: ' + ' | '.join([m.text for m in chat]))
        if dead_module is not None and dead_module.observe is not None:
            stage, progress = yield from self._read_stage(dead_module)
            death_snap = self._build_snapshot(dead_module, stage, progress)
            for line in dead_module.observe(death_snap, quest_step('wait', reason='death')):
                self.host.log(f'  {line}')
        for latch in [self._provisioned, self._deposited, self._food_drawn, self._food_redrawn, self._potions_drawn, self._coins_drawn]:
            latch.discard(dead_id)
        self._forget_step()
        return True

    def _note_near_death(self, id, module, desc, why):
        note = self._near_deaths.note(id, desc, _now_ms(), getattr(module, 'max_near_deaths', None))
        self._log(f'{desc}: {why} ({note.count}/{note.cap})')
        if note.until is not None:
            self.running_id = None
            self._forget_step()

    def _clear_draws(self, id):
        self._escape_draws.pop(id, None)
        self._banked_draws.pop(id, None)
        self._failed_draws.discard(id)
        self._food_redrawn.discard(id)
        self._room_notes.clear()

    def _forget_step(self):
        self._room_notes.clear()
        self._reset_watchdog()
        self._step_sub_log = set()
        self._last_step_logged = ''
        self._wait_key = ''
        self._wait_count = 0

    def _recover_area(self, picked, elig):
        tile = game.tile()
        if tile is None:
            return False
        for definition in QUEST_DEFS:
            module = definition.module()
            step = module.recover(tile) if module.recover is not None else None
            if step is None:
                continue
            id = module.record.id
            rows = self._apply_blocked(queue_rows(self._order, picked, elig, self._parked, self.running_id))
            description = describe_step(step)
            self.host.note_state(rows, id, description, self._no_progress_count, len(self._parked))
            self.host.log(f'{module.record.name}: recovering: {description}')
            ok = yield from execute_step(step, module.hops or [], self._log)
            if ok:
                self._recovery_tries.pop(id, None)
                self._reset_watchdog()
            else:
                tries = self._recovery_tries.get(id, 0) + 1
                self._recovery_tries[id] = tries
                if tries >= RETREAT_GIVE_UP:
                    self.host.finish(f'could not recover from {module.record.name}: {description} after {tries} attempts')
            return True
        self._recovery_tries.clear()
        return False

    def _prepare_resume(self, module, id, snap, rows, step=None):
        from rs2004.quests.engine.resume_preparation import resume_preparation
        from rs2004.bank import NEARBY_BANK_RADIUS
        from rs2004.traversal import nearest_bank

        if id in self._freshened or snap.journal != 'in_progress' or inventory.count_by_id(431) > 0:
            return False
        plan = resume_preparation(module, snap, inventory.items(), self.host.food_item())
        if plan is None:
            self._freshened.add(id)
            return False
        if snap.tile is None or game.in_combat() or (step is not None and step.kind == 'deposit'):
            return False
        nearby = nearest_bank(snap.tile)
        stand = nearby['tile'] if nearby is not None else None
        at_bank = stand is not None and stand['level'] == snap.tile.level and Tile(stand['x'], stand['z'], stand['level']).distance_to(snap.tile) <= NEARBY_BANK_RADIUS
        bank_step = step is not None and step.kind in ['scan_bank', 'withdraw']
        if not at_bank and not bank_step:
            return False
        destination = step.bank if bank_step else None
        if at_bank:
            destination = Tile(stand['x'], stand['z'], stand['level']) if stand is not None else None
        tries = self._freshen_tries.get(id, 0) + 1
        self._freshen_tries[id] = tries
        self.host.note_state(rows, id, 'preparing inventory for resumed quest', self._no_progress_count, len(self._parked))
        prepared = yield from execute_step(quest_step('deposit', keep=[], keep_ids=plan.keep_ids, bank=destination, leave_open=True), module.hops or [], self._log)
        if prepared:
            for cap in plan.caps:
                while inventory.count_by_id(cap.id) > cap.qty:
                    ready = yield from bank.backpack_ready(log=self._log)
                    if not ready:
                        prepared = False
                        break
                    item = ([item for item in bank.side_items() if item.id == cap.id] or [None])[0]
                    ops = [op for op in item.actions() if op.lower().replace('-', ' ') == 'deposit 1'] if item is not None else []
                    before = inventory.count_by_id(cap.id)
                    if not ops or not item.interact(ops[0]):
                        prepared = False
                        break
                    prepared = yield from execution.delay_until(lambda: inventory.count_by_id(cap.id) < before, 3000)
                    if not prepared:
                        break
                if not prepared:
                    break
        self._refresh_bank_counts()
        yield from modals.close_if_open()
        if prepared:
            self._freshened.add(id)
        elif tries >= FRESH_GIVE_UP:
            self._block(id, ['could not prepare inventory: bank unreachable or deposit refused'])
            self.running_id = None
        return True

    def _freshen_pack(self, module, id, snap, rows):
        """Banks the pack to nothing before a quest opens; True when the pass should yield after the trip. Use with
        yield from."""
        carried = inventory.used()
        if snap.journal == 'not_started' and carried == 0:
            self._freshened.add(id)
        if not should_freshen_pack(snap.journal, carried, id in self._freshened):
            return False
        tries = self._freshen_tries.get(id, 0) + 1
        self._freshen_tries[id] = tries
        self.host.note_state(rows, id, 'banking the pack to nothing', self._no_progress_count, len(self._parked))
        self.host.log(f'{module.record.name} not started, banking {carried} carried slot(s) so it provisions from empty ({tries}/{FRESH_GIVE_UP})')
        emptied = yield from execute_step(quest_step('deposit', keep=[], keep_ids=list(UNBANKABLE_IDS), bank=bank_for(module), leave_open=True), module.hops or [], self._log)
        if emptied:
            self._freshened.add(id)
        elif tries >= FRESH_GIVE_UP:
            self._block(id, ['could not prepare inventory: bank unreachable or deposit refused'])
            self.running_id = None
        yield from bank.wait_ready(3000)
        self._refresh_bank_counts()
        yield from modals.close_if_open()
        return True

    # Why: exit comes first for the quests whose last step leaves them somewhere the walker has no route out of.
    # Why: the bank walk itself is a scan_bank, so it picks the nearest reachable bank like every other bank leg.
    # Why: bounded, since a bot parked on the wrong side of a broken route still finishes its queue.
    def _try_leave(self, module):
        from rs2004.quests.exec.walkout import leave_strand
        escaped = yield from leave_strand([module], self._strands, self._log)
        return escaped

    def _retreat_to_bank(self, module, id, rows):
        """Drives a finished quest's character back to a bank before the queue moves on. Use with yield from."""
        tries = self._retreat_tries.get(id, 0) + 1
        self._retreat_tries[id] = tries
        if tries > RETREAT_GIVE_UP:
            self.host.finish(f'could not leave {module.record.name} after {RETREAT_GIVE_UP} attempts')
            return False
        self.host.note_state(rows, id, 'walking back to a bank', self._no_progress_count, len(self._parked))
        self.host.log(f'{module.record.name} finished — walking back to a bank ({tries}/{RETREAT_GIVE_UP})')
        if module.exit is not None:
            out = yield from run_maybe(module.exit(self._log))
            if not out:
                return False
        banked = yield from execute_step(quest_step('scan_bank', bank=bank_for(module)), module.hops or [], self._log)
        if not banked:
            escaped = yield from self._try_leave(module)
            if escaped:
                self._retreat_tries.pop(id, None)
            return False
        self._retreated.add(id)
        return True

    def _reset_watchdog(self):
        self._visited_travel_areas.clear()
        self._watchdog.reset()
        self._failed_watchdog.reset()
        self._pending_failure = None
        self._no_progress_count = 0
        self._tracker.reset()
        self._fail_streak = 0
        self._combat_idle_since = None
        self._progress_key = ''
        self._progress_at = 0
        self._partner_progress = ''
        self._partner_progress_at = 0

    def _combat_advancing(self, snap):
        if not game.in_combat():
            self._combat_idle_since = None
            return False
        xp = snap.combat_xp or 0
        if self._combat_idle_since is None or xp != self._combat_xp:
            self._combat_idle_since = _now_ms()
        self._combat_xp = xp
        return _now_ms() - self._combat_idle_since < COMBAT_STALL_MS

    def _apply_user_skip(self, id, elig):
        """The console's skip: stops the running quest for this session and moves on. A park is temporary (retried
        later); a skip blocks the quest for the session."""
        name = elig[id].name if id in elig else id
        self.host.log(f'skip requested — blocking {name} for this session')
        self._block(id, ['skipped by user this session'], False)
        self._parked.discard(id)
        self._clear_draws(id)
        for table in [self._parked_reasons, self._park_counts, self._freshen_tries, self._retreat_tries]:
            if id in table:
                del table[id]
        for latch in [self._provisioned, self._deposited, self._freshened, self._food_drawn, self._food_redrawn, self._potions_drawn,
                      self._coins_drawn, self._retreated]:
            latch.discard(id)
        self._wait_key = ''
        self._wait_count = 0
        self._step_sub_log = set()
        self._last_step_logged = ''
        self.running_id = None

    def _block(self, id, reasons, report=True):
        if report:
            self._report(id, '; '.join(reasons), 'blocked')
        self._blocked[id] = reasons
        self._reset_watchdog()

    def _park_or_give_up(self, id, name, reasons=None):
        reasons = list(reasons or [])
        if not reasons and self._last_step_logged:
            reasons = [f'no progress on {self._last_step_logged}']
        self._report(id, '; '.join(reasons) or 'quest parked without progress')
        if reasons:
            self._parked_reasons[id] = reasons
        else:
            self._parked_reasons.pop(id, None)
        count = self._park_counts.get(id, 0) + 1
        self._park_counts[id] = count
        if count >= PARK_GIVE_UP:
            self.host.log(f'{name} parked {PARK_GIVE_UP}x with no progress — giving up')
            self._block(id, [f'parked {PARK_GIVE_UP}x with no progress — giving up'])
            return
        self.host.log(f'parking {name} (park {count}/{PARK_GIVE_UP})')
        self._parked.add(id)

    def _apply_blocked(self, rows):
        out = []
        for r in rows:
            if self._near_deaths.held(r.id, _now_ms()):
                out.append(QueueRow(r.id, r.name, 'BLOCKED', ['cooling down after repeated fight losses']))
                continue
            blocked = self._blocked.get(r.id)
            if blocked is not None:
                out.append(QueueRow(r.id, r.name, 'BLOCKED', blocked))
                continue
            reasons = self._parked_reasons.get(r.id)
            if reasons is not None and r.status == 'PARKED':
                out.append(QueueRow(r.id, r.name, r.status, reasons))
                continue
            out.append(r)
        return out

    def _build_snapshot(self, module, stage=None, progress=None):
        held = inventory.items()
        worn = equipment.items()
        combat_xp = 0
        for skill in ['attack', 'strength', 'defence', 'ranged', 'magic', 'hitpoints']:
            combat_xp += skills.xp(skill)
        return QuestSnapshot(
            journal=quests.status(module.record.name),
            inv=_counts_by_name(held),
            inv_ids=_counts_by_id(held),
            worn=set([it.name.lower() for it in worn if it.name]),
            worn_ids=set([it.id for it in worn]),
            no_progress=self._no_progress_count,
            bank_coins=self._last_bank_counts.get('coins', 0),
            stage=stage,
            progress=progress,
            bank={k: v for k, v in self._last_bank_counts.items()},
            bank_ids={k: v for k, v in self._last_bank_id_counts.items()},
            bank_known=self._bank_known,
            tile=game.tile(),
            prayer=skills.effective('prayer'),
            combat_level=game.combat_level(),
            attack=skills.level('attack'),
            defence=skills.level('defence'),
            strength=skills.level('strength'),
            hitpoints=skills.level('hitpoints'),
            prayer_level=skills.level('prayer'),
            ranged=skills.level('ranged'),
            magic=skills.effective('magic'),
            mining=skills.effective('mining'),
            free_slots=inventory.free(),
            combat_xp=combat_xp,
        )

    def _read_player_state(self):
        skill_names = set()
        for r in self._records:
            for s in r.requirements.skills or []:
                skill_names.add(s.skill)
        skill_levels = {}
        for name in skill_names:
            skill_levels[name] = skills.level(name)
        # Why: completion is read from every known quest, so a prerequisite without a module yet (Biohazard for
        # Underground Pass, Heroes' Quest for Legends) can still be satisfied.
        completed = set()
        for r in QUESTS:
            if quests.status(r.name) == 'complete':
                completed.add(r.id)
        return PlayerState(quests.points(), skill_levels, completed)

    def _read_item_snapshot(self):
        wanted = set()
        for r in self._records:
            for it in r.items:
                wanted.add(it.name)
        worn = [it.name.lower() for it in equipment.items() if it.name]
        counts = {}
        for name in wanted:
            key = name.lower()
            counts[key] = inventory.count(name) + len([w for w in worn if w == key]) + self._last_bank_counts.get(key, 0)
        return BankInventorySnapshot(counts, self._bank_known)

    def _refresh_bank_counts(self):
        if not bank.ready():
            return
        items = bank.items()
        self._last_bank_counts = _counts_by_name(items)
        self._last_bank_id_counts = _counts_by_id(items)
        self._bank_known = True

    def coordination_progress(self):
        return self._coordination

    @property
    def bank_stock(self):
        return self._last_bank_counts


    def _needs_preparation(self, request, stock):
        return any([skills.level(req.skill) < req.level for req in ((request.skills if request.skills is not None else []))]) or any([((stock.get(req.item.lower()) if stock.get(req.item.lower()) is not None else 0)) < req.count for req in ((request.items if request.items is not None else []))]) or not not request.food and ((stock.get(request.food.item.lower()) if stock.get(request.food.item.lower()) is not None else 0)) < request.food.count


    def _current_rows(self):
        player = self._read_player_state()
        items = self._read_item_snapshot()
        elig = {_k: _v for _k, _v in [[record.id, evaluate(record, player, items, quests.status(record.name))] for record in self._records]}
        return self._apply_blocked(queue_rows(self._order, self.host.picked_ids(), elig, self._parked, self.running_id))


    def _preparation_note(self, id, message):
        self._incidents.steps[id] = message
        self.host.note_state(self._current_rows(), id, message, self._no_progress_count, len(self._parked))


    def _run_preparation(self):
        task = self._preparation
        if not task:
            return
        module = def_by_id(task.id)

        def log(message):
            return self.host.log(f'{module.record.name}: {message}')

        if self.host.consume_skip():
            _fn54 = getattr(self.host, 'stop_preparation', None)
            if _fn54 is not None:
                _fn54()
            task.skip = True
            if task.phase != 'bank':
                task.phase = 'restore'
        else:
            _fn56 = getattr(self.host, 'consume_restart', None)
            if (_fn56() if _fn56 is not None else None):
                _fn57 = getattr(self.host, 'stop_preparation', None)
                if _fn57 is not None:
                    _fn57()
                task.retry = True
                if task.phase != 'bank':
                    task.phase = 'restore'
        if event_signal.pending():
            return
        try:
            if task.phase == 'bank':
                self._preparation_note(task.id, 'banking before quest preparation')
                _w58 = yield from task.reset.prepare(module, self._build_snapshot(module), log)
                if not (_w58):
                    escaped = yield from self._try_leave(module)
                    task.tries = 0 if escaped else task.tries + 1
                    if task.tries >= FRESH_GIVE_UP:
                        self.host.finish(f"cannot safely prepare {module.record.name}: {task.reset.reason or 'could not reach the bank'}")
                    return
                task.tries = 0
                self._refresh_bank_counts()
                _v59 = quest_preparation_request(module, self.host.food_item(), quests.status(module.record.name), self._last_bank_counts, self._last_bank_id_counts, task.progress)
                previous_food = task.request.food
                task.request = (_v59 if _v59 is not None else task.request)
                if task.request.food is None:
                    task.request.food = previous_food
                _merged60 = {}
                for _k, _v in (task.request._fields if isinstance(task.request, Record) else task.request).items():
                    _merged60[_k] = _v
                for _k, _v in {'items': list(task.request.items or []) + list(task.stage_items or []) + list(task.reset.supplies)}.items():
                    _merged60[_k] = _v
                task.request = Record(_merged60)
                task.phase = ('restore' if task.skip or task.retry else 'work')
            if task.phase == 'work':
                result = yield from self.host.prepare(task.request)
                died = yield from self._recover_death_if_pending()
                if died:
                    return
                _fn61 = getattr(self.host, 'preparation_status', None)
                _v62 = (_fn61() if _fn61 is not None else None)
                self._preparation_note(task.id, (_v62 if _v62 is not None else 'preparing quest requirements'))
                if result == 'working':
                    return
                _fn63 = getattr(self.host, 'stop_preparation', None)
                if _fn63 is not None:
                    _fn63()
                task.phase = 'restore'
            self._preparation_note(task.id, 'leaving quest preparation activity')
            _fn64 = getattr(self.host, 'exit_preparation', None)
            if _fn64 is not None:
                yield from _fn64()
            self._preparation_note(task.id, 'restoring quest inventory and equipment')
            _c65 = task.reset.pending
            if _c65:
                _w66 = yield from task.reset.restore(log, self._refresh_bank_counts)
                _c65 = not (_w66)
            if _c65:
                task.tries += 1
                if task.tries >= FRESH_GIVE_UP:
                    self.host.finish(f'cannot restore {module.record.name}: {task.reset.reason}')
                return
            self._preparation = None
            self._reset_watchdog()
            self._provisioned.discard(task.id)
            self._clear_draws(task.id)
            self._food_drawn.discard(task.id)
            self._potions_drawn.discard(task.id)
            self._coins_drawn.discard(task.id)
            self._deposited.add(task.id)
            self._freshened.add(task.id)
            _fn67 = getattr(module, 'on_start', None)
            if _fn67 is not None:
                _fn67()
            if task.skip:
                self._apply_user_skip(task.id, {})
            elif task.error:
                self._block(task.id, [task.error])
                self.running_id = None
            else:
                if task.retry:
                    self._prepared.discard(task.id)
                else:
                    self._prepared.add(task.id)
                log('requirements ready; resuming quest')
        except Exception as error:
            if getattr(error, 'name', '') == 'ScriptAborted':
                raise error
            died = yield from self._recover_death_if_pending()
            if died:
                return
            self._report(task.id, 'quest preparation failed: ' + str(error))
            _fn68 = getattr(self.host, 'stop_preparation', None)
            if _fn68 is not None:
                _fn68()
            task.error = (str(error) if isinstance(error, Exception) else str(error))
            if task.reset.pending:
                task.phase = 'restore'
            task.tries += 1
            if task.tries >= FRESH_GIVE_UP:
                self.host.finish(f'cannot safely finish preparation for {module.record.name}: {task.error}')


    def _begin_recovery(self, id, reason, force_bank=False):
        if not force_bank:
            self._report(id, reason)
        _fn69 = getattr(self.host, 'automatic_recovery', None)
        if not (_fn69() if _fn69 is not None else None):
            return False
        _v70 = self._restart_counts.get(id)
        count = ((_v70 if _v70 is not None else 0)) + 1
        self._restart_counts[id] = count
        self._reset_watchdog()
        self._wait_key = ''
        self._wait_count = 0
        if count > 2:
            self._recovery = Record({
                'id': id,
                'mode': 'bank',
                'reset': QuestBankReset(self.host.food_item()),
                'tries': 0,
                'abort': f'{reason}; refresh and bank restart exhausted; aborted for this session',
                'manual': force_bank,
            })
        else:
            self._recovery = Record({
                'id': id,
                'mode': ('bank' if force_bank or count == 2 else 'refresh'),
                'manual': force_bank,
                'reset': QuestBankReset(self.host.food_item()),
                'tries': 0,
            })
            self.host.log(f'{(def_by_id(id).record if def_by_id(id) is not None else None).name}: {reason}; {self._recovery.mode} recovery ({count}/2)')
        return True


    def _run_recovery(self):
        task = self._recovery
        if not task:
            return
        module = def_by_id(task.id)
        if self.host.consume_skip():
            task.skip = True
            task.mode = 'bank'
        _fn71 = getattr(self.host, 'consume_restart', None)
        if (_fn71() if _fn71 is not None else None):
            task.manual = True
            task.mode = 'bank'
        if event_signal.pending():
            return
        try:
            self._preparation_note(task.id, ('refreshing quest state' if task.mode == 'refresh' else 'restarting from a clean bank loadout'))
            if task.mode == 'refresh':
                yield from modals.close_if_open()
                _fn72 = getattr(module, 'on_start', None)
                if _fn72 is not None:
                    _fn72()
                if not game.in_combat():
                    yield from quests.journal(module.record.name)
                    yield from modals.close_if_open()
            else:
                _w73 = yield from task.reset.tick(module, self._build_snapshot(module), lambda message: self.host.log(message), self._refresh_bank_counts)
                if not (_w73):
                    escaped = yield from self._try_leave(module)
                    task.tries = 0 if escaped else task.tries + 1
                    if task.tries >= FRESH_GIVE_UP:
                        self.host.finish(f'cannot safely restart {module.record.name}: {task.reset.reason}')
                    return
                self._prepared.discard(task.id)
                self._provisioned.discard(task.id)
                self._deposited.add(task.id)
                self._freshened.add(task.id)
                self._clear_draws(task.id)
                self._food_drawn.discard(task.id)
                self._potions_drawn.discard(task.id)
                self._coins_drawn.discard(task.id)
                _fn74 = getattr(module, 'on_start', None)
                if _fn74 is not None:
                    _fn74()
            self._recovery = None
            self._reset_watchdog()
            self._last_step_logged = ''
            if task.skip:
                self._apply_user_skip(task.id, {})
            elif task.abort:
                self._block(task.id, [task.abort], not task.manual)
                self.running_id = None
        except Exception as error:
            if getattr(error, 'name', '') == 'ScriptAborted':
                raise error
            task.tries += 1
            if task.tries >= FRESH_GIVE_UP:
                self.host.finish(f'cannot safely restart {module.record.name}: {(str(error) if isinstance(error, Exception) else str(error))}')


    def _prepare_candidate(self, id, module, snap):
        if not callable(getattr(self.host, 'prepare', None)) or id in self._prepared or snap.journal == 'complete':
            return False
        stock = {name: count for name, count in self._last_bank_counts.items()}
        ids = {key: count for key, count in self._last_bank_id_counts.items()}
        for item in inventory.items() + equipment.items():
            if getattr(item, 'noted', False):
                continue
            if item.name:
                name = item.name.lower()
                stock[name] = stock.get(name, 0) + item.count
            ids[item.id] = ids.get(item.id, 0) + item.count
        request = quest_preparation_request(module, self.host.food_item(), snap.journal, stock, ids, snap.progress)
        if request is not None and self._needs_preparation(request, stock):
            self._preparation = Record({'id': id, 'request': request, 'progress': snap.progress, 'reset': QuestBankReset(self.host.food_item()), 'phase': 'bank', 'tries': 0})
            yield from self._run_preparation()
            return True
        if id != 'ikov' or (snap.bank_known and snap.stage is not None):
            self._prepared.add(id)
        return False

    def _monitor_progress(self, id, step, snap, combat_active):
        waiting = getattr(self.host, 'waiting_for_partner', None)
        partner_waiting = step.kind in ['wait', 'custom'] and step.cooperative == True and waiting is not None and waiting(id)
        if not self._journal_wait(step, snap, def_by_id(id), partner_waiting):
            self._pending_failure = None
        signature = progress_signature(snap if step.navigation_progress else snap.with_fields({'tile': None}))
        key = f'{id}|{signature}'
        if partner_waiting:
            partner_key = getattr(self.host, 'partner_progress_key', None)
            progress_key = key + '|' + (partner_key(id) if partner_key is not None else '')
            if progress_key != self._partner_progress:
                self._partner_progress = progress_key
                self._partner_progress_at = _now_ms()
            elif _now_ms() - self._partner_progress_at >= 600000:
                if self._park_at_handoff(id, step, snap) or self._begin_recovery(id, 'ten minutes without partnership progress'):
                    return None
            self._watchdog.reset()
            self._failed_watchdog.reset()
            self._no_progress_count = 0
        else:
            self._partner_progress = ''
        rest = take_rest()
        if self._automatic_recovery():
            self._progress_at += rest
            if key != self._progress_key:
                self._visited_travel_areas.clear()
            module = def_by_id(id)
            area = module.travel_area(snap.tile) if snap.tile is not None and module is not None and module.travel_area else None
            new_area = area and area != 'unknown' and area not in self._visited_travel_areas
            if new_area:
                self._visited_travel_areas.add(area)
            if key != self._progress_key or combat_active or partner_waiting or new_area:
                self._progress_key = key
                self._progress_at = _now_ms()
            elif _now_ms() - self._progress_at >= 300000:
                if self._park_at_handoff(id, step, snap):
                    return None
                reason = 'five minutes without navigation, quest, inventory or combat progress' if step.navigation_progress else 'five minutes without quest, inventory or combat progress'
                self._begin_recovery(id, reason)
                return None
        return partner_waiting

    def _journal_wait(self, step, snap, module, partner_waiting):
        return not partner_waiting and step.kind == 'wait' and snap.stage is None and module is not None and (module.read_progress is not None or module.read_stage is not None)

    def _execute_traced(self, id, step, hops, verbose, started_at):
        log = _SubLog(self, verbose)
        ok = yield from execute_step(step, hops, log)
        self._incidents.trace(id, describe_step(step), ok, _now_ms() - started_at, log.dialogue, log.trade)
        return ok

    def _report(self, id, reason, status='open', step=None):
        if not self._incidents.enabled():
            return
        skip_pending = getattr(self.host, 'skip_pending', None)
        restart_pending = getattr(self.host, 'restart_pending', None)
        if (callable(skip_pending) and skip_pending()) or (callable(restart_pending) and restart_pending()):
            return
        if (self._preparation and (self._preparation.skip or self._preparation.retry)) or (self._recovery and (self._recovery.skip or self._recovery.manual)):
            return
        self._incidents.report(id, reason, status, step=step, engine=self)

    def _confirm_failure(self, id, module, snap, combat_active):
        pending = self._pending_failure
        if pending is None or (pending.stage is not None and snap.stage is None and not combat_active):
            return False
        self._pending_failure = None
        if not combat_active and progress_signature(snap) == pending.signature:
            self.host.log(f'no progress after {self._no_progress_count} steps on {module.record.name}')
            if not self._begin_recovery(id, 'no progress after failed step'):
                self._park_or_give_up(id, module.record.name)
                self._reset_watchdog()
                self.running_id = None
            return True
        self._failed_watchdog.reset()
        self._no_progress_count = 0
        snap.no_progress = 0
        return False

    def _park_at_handoff(self, id, step, snap):
        if step.kind != 'custom' or step.handoff_at is None or snap.tile is None or step.handoff_at.distance_to(snap.tile) > 2:
            return False
        self._park_or_give_up(id, def_by_id(id).record.name, [f'partner handoff stalled at the meeting point: {step.name}'])
        self.running_id = None
        self._reset_watchdog()
        return True

    def _choose_session_quest(self, selectable, elig, picked):
        if not self._session_start:
            return False
        statuses = {candidate.record.id: quests.status(candidate.record.name) for candidate in QUEST_DEFS
                    if candidate.record.id in selectable}
        if (self._previous_quest and statuses.get(self._previous_quest) == 'unknown') or (statuses and all([status == 'unknown' for status in statuses.values()])):
            self.host.note_state(queue_rows(self._order, picked, elig, self._parked, None), None, 'waiting for quest journal', 0, len(self._parked))
            return True
        underway = [id for id in self._order if statuses.get(id) == 'in_progress' and elig[id].status == 'READY']
        self.running_id = self._previous_quest if self._previous_quest in underway else (underway[0] if underway else None)
        return False

    def _at_bank(self, tile):
        from rs2004.bank import NEARBY_BANK_RADIUS
        from rs2004.traversal import nearest_bank
        if tile is None:
            return False
        nearest = nearest_bank(tile)
        if nearest is None:
            return False
        stand = nearest['tile']
        return stand['level'] == tile.level and Tile(stand['x'], stand['z'], stand['level']).distance_to(tile) <= NEARBY_BANK_RADIUS

    def _announce_step(self, id, module, snap, step, step_desc, verbose):
        now = _now_ms()
        attempt = self._tracker.open(f'{id}|{step_desc}', now)
        step_line = f'{module.record.name}: {step_desc}'
        fresh = step_line != self._last_step_logged
        # Why: re-deciding the same step is how this engine loops, so repeats are silent by default.
        # Why: the heartbeat stops a long mine, smelt and hammer chain, all called 'smith 8 nails', from looking like a
        # hang.
        announce = verbose or fresh or self._tracker.beat(now)
        if announce:
            stage_text = snap.stage if snap.stage is not None else '?'
            context = f'stage {stage_text} · {format_tile(snap.tile)} · {snap.free_slots} free'
            repeat = f' — attempt {attempt}, {format_duration(self._tracker.elapsed(now))} on this step' if attempt > 1 else ''
            prefix = ''
            if verbose:
                self._tick += 1
                prefix = f'[t{self._tick}] '
            self.host.log(f'{prefix}{step_line}{repeat} · {context}')
            self._last_step_logged = step_line
            self._step_sub_log = set()
            if module.observe is not None:
                for line in module.observe(snap, step):
                    self.host.log(f'  {line}')

        return announce

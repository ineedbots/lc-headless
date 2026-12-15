"""Ported from rs2b0t's src/bot/api/ai/quests/exec/fight.ts (MIT, see thirdparty/rs2b0t)."""

import _core
import time
from rs2004.quests.fight.decide import decide_fight, FIGHT_RETARGET_MAX, FightWatch, start_gate
from rs2004.quests.fight.escape import ESCAPE_SENDS, escape_teleports, walk_out_risk
from rs2004.quests.fight.leave import priced_loss_per_minute
from rs2004.quests.fight.melee import fighter_vs, foe_by_npc, foe_peak_hit, worn_bonuses
from rs2004.traversal import nearest_bank_reachable, _bank_tile
from rs2004 import execution
from rs2004.catalogs.combat import food_heal_amount
from rs2004.catalogs.record import Record
from rs2004.catalogs.tasks import sustain
from rs2004.dialogue import modals
from rs2004.entities import npcs
from rs2004.execution import event_signal
from rs2004.game import game, reader, skills
from rs2004.items import equipment, inventory
from rs2004.navigation import navigator, reachability
from rs2004.quests.prayer import PROTECTION_NAME, hold_protection, quest_prayer_state
from rs2004.reach import find_scene_target
from rs2004.tabs import prayer, quests
from rs2004.traversal import execute_teleport_hop, traversal

__all__ = ['fight_loop', 'take_lost_fight', 'run_fight_step']

MISSING_TO_WIN = 3
TOP_UP_LOOKS = 10
PROGRESS_EVERY_MS = 30000
DEFAULT_RADIUS = 16
DEFAULT_BUDGET_MS = 180000
SPAWN_WAIT_TICKS = 10
EAT_ANIM = 829


def fight_loop(env, o):
    """Why: eating clears the attack, so the loop judges leaving before the bite, eats, and only then sends the attack again. Why: at full hitpoints the top-up spends no tick on upkeep, so the protection is raised and confirmed here or the opening hit lands unprotected."""
    stopped = Record({'outcome': 'stopped', 'why': 'the bot had to yield'})
    for i in range(TOP_UP_LOOKS):
        v = env.look()
        gate = start_gate(v.hp, v.max_hp, v.food, o.peak_hit)
        if gate == 'go':
            break
        if gate == 'refuse':
            return Record({'outcome': 'refused', 'why': f'hitpoints {v.hp}/{v.max_hp} with no food left'})
        _w1 = yield from env.upkeep()
        if not (_w1):
            break
        _w2 = yield from env.tick()
        if not (_w2):
            return stopped
    _w3 = yield from env.protect()
    if not (_w3):
        o.log(f'fight: {o.label}: the protection prayer is not up before the first attack, fighting on food alone')
    start = env.now()
    active = [None]

    def engage():
        watch = FightWatch(o.peak_hit, o.priced)
        active[0] = watch
        watch.observe(env.now(), env.look())
        _w4 = yield from env.attack()
        if not (_w4):
            return False
        watch.clicked(env.now())
        return True

    _w5 = yield from engage()
    if not (_w5):
        return Record({'outcome': 'dropped', 'why': 'the attack could not be sent'})
    turns = 0
    turned = False
    missing = 0
    logged = start
    while env.now() - start < o.budget_ms:
        _w6 = yield from env.tick()
        if not (_w6):
            return stopped
        v = env.look()
        if not v.alive:
            if turned and env.resume():
                turned = False
                yield from engage()
                continue
            missing += 1
            if missing >= MISSING_TO_WIN:
                return Record({'outcome': 'won', 'why': ''})
            continue
        missing = 0
        now = env.now()
        watch = active[0]
        r = watch.observe(now, v)
        r.can_retarget = r.can_retarget and turns < FIGHT_RETARGET_MAX
        if now - logged >= PROGRESS_EVERY_MS:
            logged = now
            bar = (f'its health {v.health}/{v.total}' if v.total > 0 else 'no hit on it yet')
            o.log(f"fight: {o.label} after {round((now - start) / 1000)}s: {bar}; hitpoints {v.hp}/{v.max_hp}, {v.food} food, losing {f'{r.rate:.0f}'} a minute (priced {f'{r.priced:.0f}'})")
        verdict = decide_fight(r, o.leave)
        if verdict.action == 'leave' or verdict.action == 'drop':
            return Record({'outcome': ('left' if verdict.action == 'leave' else 'dropped'), 'why': verdict.why})
        if verdict.action == 'retarget':
            if env.retarget():
                turns += 1
                turned = True
                o.log(f'fight: {verdict.why}: turning to it')
                yield from engage()
                continue
            turns = FIGHT_RETARGET_MAX
        _w7 = yield from env.upkeep()
        if _w7:
            continue
        _c8 = verdict.action == 'attack'
        if _c8:
            _w9 = yield from env.attack()
            _c8 = _w9
        if _c8:
            watch.clicked(now)
    return Record({'outcome': 'timeout', 'why': f'still fighting after {round(o.budget_ms / 1000)}s'})


def attackable(npc):
    return any([(op.lower() == 'attack') for op in npc.actions()])


def pack_food():
    food = [item for item in inventory.items() if not item.noted and any([(op.lower() == 'eat') for op in item.actions()])]
    return Record({
        'bites': len(food),
        'heal': sum([food_heal_amount((item.name if item.name is not None else '')) for item in food]),
    })


def live_env(first, pray=None):
    """The live client behind a `FightEnv`, starting on `first`."""
    state = Record({'target': first, 'anim': _core.get_local_player().animation})

    def attacker():
        return ([npc for npc in npcs.all() if npc.index != state.target.index and npc.targets_me() and npc.distance() <= 2 and attackable(npc)] or [None])[0]

    def look():
        target = state.target
        npc = ([n for n in npcs.all() if n.index == target.index] or [None])[0]
        anim = _core.get_local_player().animation
        swung = anim != -1 and anim != state.anim and anim != EAT_ANIM and game.facing() == ('npc', target.index)
        state.anim = anim
        food = pack_food()
        total = npc.max_health if npc else 0
        health = npc.health if npc else 0
        unhit = total == 0 and npc and not npc.in_combat
        if npc and npc.health < target.health:
            execution.note_progress()
        if npc:
            state.target = npc
        return Record({
            'alive': npc is not None and not (health == 0 and total > 0),
            'npc_id': state.target.id, 'health': health, 'total': total, 'in_combat': npc and npc.in_combat,
            'hp': skills.effective('hitpoints'), 'max_hp': skills.level('hitpoints'),
            'food': food.bites, 'food_heal': food.heal, 'swung': swung, 'other_attacker': attacker() is not None,
            'unreachable': unhit and reachability.probeable(npc.tile()) and not reachability.can_reach(npc.tile(), adjacent_ok=True, max_steps=4096),
        })

    def attack():
        if False:
            yield
        return bool(state.target.interact('Attack'))

    def supplies():
        return (pack_food().bites, prayer.points(), prayer.active(PROTECTION_NAME[pray]) if pray else False)

    def upkeep():
        before = supplies()
        yield from sustain.run()
        return supplies() != before

    def protect():
        if not pray or prayer.active(PROTECTION_NAME[pray]):
            return True
        raised = yield from prayer.set(PROTECTION_NAME[pray], True)
        return raised

    def tick():
        yield from execution.delay_ticks(1)
        return not event_signal.pending()

    def retarget():
        other = attacker()
        if other:
            state.target = other
        return other is not None

    def resume():
        again = ([n for n in npcs.all() if n.index == first.index] or [None])[0]
        if again:
            state.target = again
        return again is not None

    return Record({'look': look, 'attack': attack, 'upkeep': upkeep, 'protect': protect, 'tick': tick,
                   'retarget': retarget, 'resume': resume, 'now': lambda: time.time() * 1000})


def pick_target(step, radius):
    matches = [npc for npc in npcs.all() if ((npc.id == step.npc_id if step.npc_id is not None else npc.name == step.npc)) and attackable(npc) and npc.distance() <= radius and not npc.targets_another_player() and not (npc.health == 0 and npc.max_health > 0)]
    matches = sorted(matches, key=lambda n: (not n.targets_me(), n.distance()))
    return (matches[0] if matches else None)


def price_for(npc_id, step):
    """The fight's price and the foe's hardest hit from the content stats; 0 when the npc has none."""
    foe = foe_by_npc(npc_id)
    if not foe:
        return Record({'priced': (step.priced_per_minute if step.priced_per_minute is not None else 0), 'peak_hit': 0})
    levels = Record({
        'attack': skills.level('attack'),
        'strength': skills.level('strength'),
        'defence': skills.level('defence'),
        'magic': skills.level('magic'),
    })
    fighter = fighter_vs(levels, worn_bonuses([item.id for item in equipment.items()]), foe)
    return Record({
        'priced': (step.priced_per_minute if step.priced_per_minute is not None else priced_loss_per_minute(foe, fighter, step.pray)),
        'peak_hit': foe_peak_hit(foe),
    })


def walk_out(step, log):
    here = game.tile()
    dest = step.retreat
    if here and not dest:
        bank = nearest_bank_reachable(here, navigator)
        dest = _bank_tile(bank) if bank else None
    _c25 = dest
    if _c25:
        _w26 = yield from traversal.walk_resilient(dest, radius=3, attempts=2, timeout_ms=120000, log=log)
        _c25 = _w26
    if _c25:
        return True
    log('fight: no walk out of the fight landed')
    return False


def pack_counts():
    counts = {}
    for item in inventory.items():
        if item.name:
            _v27 = counts.get(item.name.lower())
            counts[item.name.lower()] = ((_v27 if _v27 is not None else 0)) + item.count
    return counts


def teleport_out(log):
    """Why: a teleport that did not land is sent again by the next way out, as a rub whose menu closed would fail the same way twice."""
    for send in range(ESCAPE_SENDS):
        ways = escape_teleports(Record({
            'items': pack_counts(),
            'magic': skills.effective('magic'),
            'quest_done': lambda quest: quests.status(quest) == 'complete',
            'from_': game.tile(),
            'worn': [(item.name if item.name is not None else '') for item in equipment.items()],
        }))
        way = ways[send % len(ways)] if ways else None
        if not way:
            log('fight: no teleport the pack pays for from here')
            return False
        if reader.modals().main != -1:
            yield from modals.close()
        landed = yield from execute_teleport_hop(way, log)
        if landed:
            return True
    return False


def leave_fight(step, peak_hit, log):
    """How a left fight got out: by teleport when the step declares an escape and the walk could kill, else on foot."""
    if game.auto_retaliate_on():
        game.set_auto_retaliate(False)
    risk = (walk_out_risk(Record({
        'hp': skills.effective('hitpoints'),
        'max_hp': skills.level('hitpoints'),
        'food': pack_food().bites,
        'peak_hit': peak_hit,
    }), step.escape) if step.escape else None)
    if risk:
        log(f'fight: teleporting out: {risk}')
        _w28 = yield from teleport_out(log)
        if _w28:
            return 'teleported out'
        log('fight: no teleport landed, walking out')
    _w29 = yield from walk_out(step, log)
    if _w29:
        return 'walked out'
    # Why: a walk that did not land leaves the account where it was losing, so a declared escape is tried even when the walk looked safe.
    _c30 = step.escape and not risk
    if _c30:
        _w31 = yield from teleport_out(log)
        _c30 = _w31
    if _c30:
        return 'teleported out after the walk failed'
    return 'no way out landed'


lost_fight = None


def take_lost_fight():
    """The last fight step's lost fight, for the engine's near-death count; reading it clears it."""
    global lost_fight
    why = lost_fight
    lost_fight = None
    return why


def release_prayer(step):
    """Why: the module upkeep drops a protection only while it declares the same one, so a prayer this step raised is dropped here."""
    hold_protection(None)
    current = quest_prayer_state.current
    protect = current.get('protect') if isinstance(current, dict) else (current.protect if current else None)
    if not step.pray or protect == step.pray:
        return
    name = PROTECTION_NAME[step.pray]
    if prayer.active(name):
        yield from prayer.set(name, False)


def run_fight_step(step, log):
    global lost_fight
    lost_fight = None
    radius = (step.radius if step.radius is not None else DEFAULT_RADIUS)
    here = game.tile()
    near = here is not None and here.level == step.anchor.level and step.anchor.distance_to(here) <= radius
    _c32 = not near
    if _c32:
        _w33 = yield from traversal.walk_resilient(step.anchor, radius=3, attempts=3, timeout_ms=90000, log=log)
        _c32 = not (_w33)
    if _c32:
        return False
    first = yield from find_scene_target(lambda: pick_target(step, radius), SPAWN_WAIT_TICKS)
    if not first:
        log(f'fight: no {step.npc} in reach of ({step.anchor.x},{step.anchor.z})')
        return False
    _o34 = price_for(first.id, step)
    priced = _o34.priced
    peak_hit = _o34.peak_hit
    if step.pray:
        hold_protection(step.pray)
    try:
        end = yield from fight_loop(live_env(first, step.pray), Record({
            'label': step.npc,
            'peak_hit': peak_hit,
            'priced': priced,
            'budget_ms': (step.budget_ms if step.budget_ms is not None else DEFAULT_BUDGET_MS),
            'leave': step.leave,
            'log': log,
        }))
    except Exception as e:
        yield from release_prayer(step)
        raise e
    yield from release_prayer(step)
    if end.outcome == 'won':
        return True
    log(f'fight: {step.npc} {end.outcome} {end.why}')
    if end.outcome == 'left':
        exit_note = yield from leave_fight(step, peak_hit, log)
        lost_fight = end.why + '; ' + exit_note
    return False

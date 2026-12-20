"""Replacement equipment follows acknowledged bank, travel and inventory updates."""

from rs2004.catalogs import dragon_shield as shield
from rs2004.clues import armour
from rs2004.catalogs.record import Record
from rs2004 import execution


def reply(value):
    return value
    yield


class ShieldWorld:
    def __init__(self, mode):
        self.mode = mode
        self.pack = []
        self.worn = []
        self.logs = []
        self.stops = []
        self.walks = 0
        self.ready_calls = 0
        self.full = mode in ['food', 'gear', 'deposit', 'full']
        if self.full:
            self.pack = [Fake(id=379 if mode == 'food' else 100, count=1, name='Lobster' if mode == 'food' else 'Keepsake', noted=mode == 'full', actions=lambda: ['Eat'] if mode == 'food' else [])]
        if mode == 'held':
            self.pack = [Fake(id=1540, count=1)]
        if mode == 'worn':
            self.worn = [Fake(id=1540, slot=5)]

    def ready(self, *args):
        self.ready_calls += 1
        return self.mode != 'ready' and not (self.mode == 'return_ready' and self.ready_calls > 1)
        yield

    def backpack(self, **opts):
        if self.mode == 'backpack_held':
            self.pack.append(Fake(id=1540, count=1))
        return self.mode != 'backpack'
        yield

    def deposit(self, item_id, count):
        if self.mode == 'deposit':
            return False
        self.pack = []
        self.full = False
        return True
        yield

    def walk(self, *args, **opts):
        self.walks += 1
        return self.mode not in ['walk', 'walk_event'] and not (self.mode == 'return_walk' and self.walks > 1)
        yield

    def talk(self, *args):
        if self.mode not in ['receipt', 'receipt_event']:
            self.pack.append(Fake(id=1540, count=1))
        return True
        yield

    def equip(self, item_id):
        if self.mode == 'equip':
            return False
        self.worn = [Fake(id=1540, slot=5)]
        return True
        yield

    def install(self):
        w = self
        spy_on(inventory, 'items', lambda: w.pack)
        spy_on(inventory, 'count_by_id', lambda item_id: sum([item.count for item in w.pack if item.id == item_id]))
        spy_on(inventory, 'is_full', lambda: w.full)
        spy_on(equipment, 'items', lambda: w.worn)
        spy_on(equipment, 'equip_by_id', self.equip)
        spy_on(bank, 'wait_ready', self.ready)
        spy_on(bank, 'backpack_ready', self.backpack)
        spy_on(bank, 'count_by_id', lambda item_id: 1 if w.mode == 'banked' else 0)
        spy_on(bank, 'deposit_x_by_id', self.deposit)
        spy_on(bank, 'withdraw_x_by_id', lambda item_id, count: reply(w.mode != 'repack'))
        spy_on(bank, 'close', lambda: reply(w.mode != 'close'))
        spy_on(bank, 'open_nearest', lambda *args: reply(w.mode != 'return_open'))
        spy_on(traversal, 'walk_resilient', self.walk)
        spy_on(event_signal, 'pending', lambda: w.mode in ['walk_event', 'receipt_event'])
        patch(shield, 'talk_strict', self.talk)
        patch(execution, 'delay_until', instant_until)


def replacement_outcomes():
    good = ['worn', 'held', 'banked', 'backpack_held', 'food', 'gear', 'normal']
    for mode in good + ['ready', 'backpack', 'deposit', 'full', 'close', 'walk', 'walk_event', 'receipt', 'receipt_event', 'equip', 'return_walk', 'return_open', 'return_ready', 'repack']:
        world = ShieldWorld(mode)
        if mode == 'repack':
            world.full = True
            world.pack = [Fake(id=100, count=1, name='Keepsake', noted=False, actions=lambda: [])]
        world.install()
        result = yield from shield.replace_missing_dragon_shield(Tile(3000, 3000, 0), 'Lobster', world.logs.append, world.stops.append)
        expect(result, mode).to_be(mode in good)
        if mode in ['walk_event', 'receipt_event']:
            expect(world.stops, mode).to_equal([])


test('shield replacement preserves spare gear and stops safely after each unacknowledged transition', replacement_outcomes)


def journal_decisions():
    from rs2004.quests.engine import quest_steps
    expect(quest_steps.talk_to('Wizard').kind).to_be('talk')
    expect(quest_steps.prepare_item('Rope', 2).prepare_items[0].count).to_be(2)
    expect(quest_steps.journal_step('complete').kind).to_be('done')
    expect(quest_steps.journal_step('unknown').reason).to_be('quest journal not loaded')
    snap = Record({'journal': 'in_progress', 'stage': None})
    expect(quest_steps.decide_journal_stage(snap, lambda current, stage: stage).reason).to_be('quest stage not readable')
    snap.stage = 3
    expect(quest_steps.decide_journal_stage(snap, lambda current, stage: stage)).to_be(3)
    snap.progress = Record({'stage': 5})
    expect(quest_steps.decide_journal_stage(snap, lambda current, stage: stage)).to_be(5)
    snap.journal = 'complete'
    expect(quest_steps.decide_journal_stage(snap, lambda current, stage: stage).kind).to_be('done')


test('journal step decisions retain unknown stages and dispatch known progress', journal_decisions)


class ArmourWorld:
    def __init__(self, mode):
        self.mode = mode
        self.pack = []
        self.worn = [Fake(id=1155, count=1, name='Bronze full helm', noted=False)]
        self.stock = [Fake(id=1163, count=1, name='Rune full helm', noted=False), Fake(id=1157, count=1, name='Steel full helm', noted=False), Fake(id=-100, count=1, noted=False)]
        self.logs = []
        self.equips = []
        self.ready_calls = 0
        self.equipped = False

    def ready(self):
        self.ready_calls += 1
        return self.mode != 'ready' and not (self.mode == 'second_ready' and self.ready_calls > 1)
        yield

    def withdraw(self, item_id):
        if self.mode == 'withdraw':
            return False
        if self.mode != 'timeout':
            self.pack.append(Fake(id=item_id, count=1, name=armour.ITEMS_BY_ID[item_id].name, noted=False))
        return True

    def equip(self, item_id):
        self.equips.append(item_id)
        self.equipped = True
        if self.mode == 'fallback' and item_id == 1163:
            return False
        incoming = [item for item in self.pack if item.id == item_id][0]
        self.pack.remove(incoming)
        self.pack += self.worn
        self.worn = [incoming]
        return True
        yield

    def deposit(self, item_id, count):
        if self.mode == 'deposit':
            return False
        self.pack = [item for item in self.pack if item.id != item_id]
        return True
        yield

    def install(self):
        w = self
        spy_on(bank, 'wait_ready', self.ready)
        spy_on(bank, 'items', lambda: w.stock)
        spy_on(bank, 'withdraw_by_id', self.withdraw)
        spy_on(bank, 'deposit_x_by_id', self.deposit)
        spy_on(bank, 'backpack_ready', lambda: reply(w.mode != 'backpack'))
        spy_on(inventory, 'items', lambda: w.pack)
        spy_on(inventory, 'count_by_id', lambda item_id: sum([item.count for item in w.pack if item.id == item_id]))
        spy_on(equipment, 'items', lambda: w.worn)
        spy_on(equipment, 'equip_by_id', self.equip)
        spy_on(event_signal, 'pending', lambda: w.mode == 'event_before' or w.mode == 'event_after' and w.equipped)
        patch(armour, 'open_clue_bank', lambda: reply(w.mode != 'open'))
        patch(execution, 'delay_until', instant_until)


def clue_armour_outcomes():
    for mode in ['normal', 'fallback', 'ready', 'withdraw', 'timeout', 'event_before', 'event_after', 'open', 'second_ready', 'backpack', 'deposit', 'keep', 'held', 'two_handed']:
        world = ArmourWorld(mode)
        if mode == 'held':
            world.pack = [world.stock[0]]
        if mode == 'two_handed':
            world.worn.append(Fake(id=1319, count=1, name='Rune 2h sword', noted=False))
            world.stock.append(Fake(id=1185, count=1, name='Rune sq shield', noted=False))
        world.install()
        result = yield from armour.wear_clue_armour(lambda name: mode == 'keep', world.logs.append)
        expect(result, mode).to_be(mode in ['normal', 'fallback', 'keep', 'held', 'two_handed'])
        if mode in ['normal', 'held', 'two_handed']:
            expect(world.equips).to_equal([1163])
        if mode == 'fallback':
            expect(world.equips).to_equal([1163, 1157])
        if mode == 'keep':
            expect(any([item.id == 1155 for item in world.pack])).to_be(True)
    expect(armour.protection(-1)).to_be(0)


test('clue armour upgrades protect kept gear, respect two-handed weapons and confirm every bank transition', clue_armour_outcomes)


def patrol_crossings():
    from rs2004.quests.defs.eadgar import storeroom
    from rs2004.game import direct_navigator
    leg = storeroom.storeroom_legs[0]
    for mode in ['normal', 'enable', 'energy', 'set_run', 'enable_timeout', 'interrupted', 'left', 'unsafe', 'walk', 'arrival']:
        state = Fake(here=leg.tiles[0], run=mode not in ['enable', 'set_run', 'enable_timeout'])
        spy_on(inventory, 'count_by_id', lambda item_id: 0)
        spy_on(game, 'tile', lambda: state.here)
        spy_on(game, 'energy', lambda: 100 if mode != 'energy' else 0)
        spy_on(game, 'run_enabled', lambda: state.run)
        def set_run(enabled):
            state.run = mode != 'enable_timeout'
            return mode != 'set_run'
        spy_on(game, 'set_run', set_run)
        spy_on(event_signal, 'pending', lambda: mode == 'interrupted')
        patch(storeroom, 'guard_tiles', lambda ids: {})
        patch(storeroom, 'safe_run', lambda *args: mode != 'unsafe')
        def walk(target, run=False):
            if mode not in ['walk', 'arrival']:
                state.here = target
            return mode != 'walk'
        spy_on(direct_navigator, 'walk', walk)
        def tick(count=1):
            if mode == 'left':
                state.here = Tile(1, 1, 0)
            return
            yield
        patch(execution, 'delay_ticks', tick)
        patch(execution, 'delay_until_ticks', instant_until_ticks)
        result = yield from storeroom.take_goutweed(lambda message: None)
        expect(result, mode).to_be(mode in ['normal', 'enable'])


test('Eadgar waits for run energy and a safe patrol window before committing one crossing', patrol_crossings)


def incident_evidence():
    from rs2004.quests.engine.incidents import QuestIncidents
    from rs2004.quests.engine.types import QuestSnapshot, QuestProgress
    logs = []
    reports = []
    host = Fake(report_quest=reports.append, log=logs.append)
    incidents = QuestIncidents(host)
    engine = Fake(_bank_known=True, _last_bank_id_counts={995: 20}, _no_progress_count=2,
                  _tracker=Fake(attempts=lambda: 3, elapsed=lambda now: 12), _restart_counts={'quest': 1}, _park_counts={'quest': 2})
    spy_on(game, 'tile', lambda: Tile(3000, 3001, 0))
    spy_on(inventory, 'items', lambda: [Fake(id=995, count=20)])
    spy_on(equipment, 'items', lambda: [])
    spy_on(chat_dialog, 'texts', lambda: ['Hello'])
    spy_on(chat_dialog, 'options', lambda: ['Continue'])
    snap = QuestSnapshot(journal='unknown', stage=None)
    incidents.observe('quest', snap)
    for index in range(15):
        incidents.trace('quest', 'walk', False, index, 'dialogue', 'trade')
    incidents.report('quest', 'no progress', engine=engine)
    expect(len(reports[0].evidence['trace'])).to_be(12)
    expect(reports[0].evidence['tile']['z']).to_be(3001)
    incidents.report('quest', 'duplicate', engine=engine)
    expect(len(reports)).to_be(1)
    snap.journal, snap.stage = 'in_progress', 3
    incidents.observe('quest', snap)
    expect(len(reports)).to_be(1)
    snap.stage = 4
    incidents.observe('quest', snap)
    expect(reports[-1].status).to_be('recovered')
    incidents.report('quest', 'failed again', engine=engine)
    incidents.report('quest', 'operator required', 'blocked')
    incidents.report('quest', 'duplicate blocked', 'blocked')
    expect(reports[-1].status).to_be('blocked')
    expect(reports[-1].evidence['outcome']).to_be('operator required')
    def unavailable():
        raise RuntimeError('no scene')
    spy_on(game, 'tile', unavailable)
    expect(incidents.evidence('quest', engine)['unavailable']).to_be(True)
    def refuse(event):
        raise RuntimeError('no sink')
    host.report_quest = refuse
    incidents.report('other', 'failed')
    expect('no sink' in logs[-1]).to_be(True)
    disabled = QuestIncidents(Fake())
    disabled.observe('quest', snap)
    disabled.trace('quest', 'walk', False, 0)
    disabled.report('quest', 'failed')
    expect(disabled.incidents).to_equal({})


test('quest incidents retain bounded evidence, deduplicate failures and require observed progress for recovery', incident_evidence)


def lighthouse_kits():
    import rs2004.quests.defs.horror.boss_kit as kit
    from rs2004.quests.defs.horror import supplies
    from rs2004.quests.engine.types import QuestSnapshot
    from rs2004.quests.food import FOOD_FLOAT
    def snapshot(**fields):
        snap = QuestSnapshot(inv_ids={379: FOOD_FLOAT}, bank_ids={}, bank_known=True, free_slots=10,
                             attack=50, magic=50, defence=40, prayer_level=50, prayer=50, worn_ids={1381, 579})
        for key, value in fields.items():
            setattr(snap, key, value)
        return snap
    expect(kit.make_room(snapshot(), True).kind).to_be('custom')
    expect(kit.make_room(snapshot(inv_ids={99999: 1}), False).kind).to_be('deposit')
    capped = kit.make_room(snapshot(inv_ids={kit.HD_ID.KEY: 2}), False)
    expect(capped.caps[0]['qty']).to_be(1)
    expect(kit.make_room(snapshot(), False).kind).to_be('wait')
    for levels, staff in [(50, 1409), (40, 1405), (30, 1397), (10, 1381)]:
        step = kit.casting_gear(snapshot(attack=levels, magic=levels, inv_ids={staff: 1}, worn_ids=set()), False)
        expect(step.kind).to_be('custom')
        spy_on(equipment, 'equip_by_id', lambda item_id: reply(True))
        result = yield from step.run(lambda message: None)
        expect(result).to_be(True)
    expect(kit.casting_gear(snapshot(bank_ids={1381: 1}, worn_ids=set()), False).kind).to_be('withdraw')
    expect(kit.casting_gear(snapshot(worn_ids=set()), False).item).to_be('Staff of air')
    expect(kit.casting_gear(snapshot(worn_ids={1381}), False).item).to_be('Wizards hat')
    expect(kit.casting_gear(snapshot(), False)).to_be_null()
    bad = snapshot(worn_ids={1381, 1127})
    removal = kit.casting_gear(bad, False)
    expect(removal.kind).to_be('custom')
    spy_on(equipment, 'unequip', lambda name: reply(True))
    yield from removal.run(lambda message: None)
    bad.free_slots = 0
    expect(kit.casting_gear(bad, True).kind).to_be('custom')
    expect(kit.score(-1)).to_be(0)
    for fields, kind in [({'magic': 12}, 'wait'), ({'prayer_level': 1}, 'wait'), ({'prayer': None}, 'wait'), ({'bank_known': False}, 'scan_bank'), ({'prayer': 0}, 'custom')]:
        expect(kit.boss_kit(snapshot(**fields), True, False).kind).to_be(kind)
    expect(kit.boss_kit(snapshot(prayer=0), True, True).kind).to_be('custom')
    expect(kit.boss_kit(snapshot(inv_ids={}), True, True).kind).to_be('custom')
    scarce = snapshot(inv_ids={99999: 1}, bank_ids={379: FOOD_FLOAT}, free_slots=0)
    expect(kit.boss_kit(scarce, False, False).kind).to_be('deposit')
    patch(supplies, 'prayer_kit', lambda *args: None)
    expect(kit.boss_kit(snapshot(), False, False)).to_be_null()
    spy_on(game, 'tile', lambda: None)
    result = yield from kit.restore_prayer(lambda message: None)
    expect(result).to_be(False)
    spy_on(game, 'tile', lambda: Tile(3000, 3000, 0))
    patch(kit, 'nearest_altar', lambda here: Fake(loc='Altar', tile=here))
    spy_on(kit.reach, 'loc_op', lambda *args, **opts: reply('done'))
    result = yield from kit.restore_prayer(lambda message: None)
    expect(result).to_be(True)


test('lighthouse kit planning rejects unsafe entries and handles casting gear, prayer and pack space', lighthouse_kits)


def banked_rune_leg_variants():
    from rs2004.quests._rune_legs import quest_rune_legs
    snap = Record({'worn': set(), 'inv': {}, 'bank': {'rune plateskirt': 1}, 'bank_known': True})
    expect(quest_rune_legs(snap, 'Rune platelegs').id).to_be(1093)
    snap.bank = {}
    snap.bank_ids = {1079: 1}
    expect(quest_rune_legs(snap, 'Rune plateskirt').id).to_be(1079)
    snap.bank_ids = {}
    expect(quest_rune_legs(snap, 'Rune plateskirt').id).to_be(1093)


test('quest rune legs prefer a banked alternate by name or exact ID before requesting a purchase', banked_rune_leg_variants)


def hero_identity_cache():
    from rs2004.quests.defs.heroquest import config
    state = Fake(name='', gang='phoenix', calls=0)
    def resolve(gang, name):
        state.calls += 1
        return state.gang
    config.reset_hero_gang_cache()
    patch(config, 'resolve_gang', resolve)
    spy_on(game, 'my_name', lambda: state.name)
    expect(config.hero_gang()).to_be('phoenix')
    expect(config.hero_gang()).to_be('phoenix')
    expect(state.calls).to_be(1)
    state.name, state.gang = 'Alice', 'blackarm'
    expect(config.hero_gang()).to_be('blackarm')
    expect(state.calls).to_be(2)
    state.name = ''
    expect(config.hero_gang()).to_be('blackarm')
    expect(state.calls).to_be(2)
    state.name, state.gang = 'Bob', 'phoenix'
    expect(config.hero_gang()).to_be('phoenix')
    expect(state.calls).to_be(3)
    config.reset_hero_gang_cache()


test('Heroes gang cache rebinds on account identity while tolerating missing login names', hero_identity_cache)


def hero_monotonic_journal():
    from rs2004.quests.defs.heroquest import journal
    from rs2004.quests.engine.types import QuestProgress
    state = Fake(name='Alice', progress=QuestProgress(journal.HERO_STAGE.PHOENIX_KILLED_GRIP))
    journal.reset_hero_quest_progress()
    spy_on(game, 'my_name', lambda: state.name)
    spy_on(quests, 'status', lambda name: 'in_progress')
    spy_on(quests, 'journal', lambda name: reply([]))
    spy_on(reader, 'modals', lambda: Fake(main=-1))
    patch(journal, 'parse_hero_quest_journal', lambda lines: state.progress)
    progress = yield from journal.read_hero_quest_progress()
    expect(progress.stage).to_be(journal.HERO_STAGE.PHOENIX_KILLED_GRIP)
    state.progress = QuestProgress(journal.HERO_STAGE.PHOENIX_CHARLIE, ['feather'])
    progress = yield from journal.read_hero_quest_progress()
    expect(progress.stage).to_be(journal.HERO_STAGE.PHOENIX_KILLED_GRIP)
    expect('feather' in progress.flags).to_be(True)
    state.name = 'Bob'
    progress = yield from journal.read_hero_quest_progress()
    expect(progress.stage).to_be(journal.HERO_STAGE.PHOENIX_CHARLIE)
    state.progress = QuestProgress(journal.HERO_STAGE.NOT_STARTED)
    progress = yield from journal.read_hero_quest_progress()
    expect(progress.stage).to_be(journal.HERO_STAGE.NOT_STARTED)
    journal.reset_hero_quest_progress()


test('Heroes journal resists same-gang regressions and clears progress for another account', hero_monotonic_journal)


def scoped_scene_walks():
    import _core
    from rs2004.scene_walk_guard import SceneWalkGuard, allowed, interaction_allowed, path_allowed, walk_to
    from rs2004.game import direct_navigator
    from rs2004.entities import Npc, Player, Loc, GroundItem
    from rs2004.items import InvItem
    spy_on(_core, 'get_x', lambda: 3000)
    spy_on(_core, 'get_z', lambda: 3000)
    spy_on(_core, 'get_level', lambda: 0)
    spy_on(_core, 'find_path', lambda x, z: [(x, z)])
    spy_on(_core, 'walk_to', lambda *args: True)
    spy_on(_core, 'walk_path', lambda *args: True)
    spy_on(_core, 'get_player_menu', lambda: ['Attack'])
    spy_on(game, '_spell', lambda name: 111)
    dest = Tile(3003, 3001, 0)
    seen = []
    def accept(here, path, interaction):
        seen.append((len(path), interaction))
        return True
    assert allowed(dest), 'guard check 18'
    expect(interaction_allowed(Fake())).to_be(True)
    expect(path_allowed([(1, 2), (3,)])).to_be(True)
    assert walk_to(dest.x, dest.z), 'guard check 19'
    with SceneWalkGuard(accept):
        assert allowed(dest), 'guard check 21'
        expect(seen[-1][0]).to_be(4)
        assert walk_to(dest.x, dest.z), 'guard check 23'
        assert direct_navigator.walk_path([(3001, 3000), (3003, 3001)]), 'guard check 24'
        with SceneWalkGuard(lambda *args: False):
            expect(walk_to(dest.x, dest.z)).to_be(False)
            expect(direct_navigator.walk(dest)).to_be(False)
            expect(direct_navigator.walk_path([(3003, 3001)])).to_be(False)
            item = InvItem()
            for kind in [Npc, Player, Loc, GroundItem]:
                target = kind()
                target._x, target._z, target._plane = 3003, 3001, 0
                target._ops = ['Attack']
                expect(target.interact('Attack')).to_be(False)
                expect(item.use_on(target)).to_be(False)
            expect(game.cast_on_npc('Wind strike', target)).to_be(False)
            expect(game.cast_on_player('Wind strike', target)).to_be(False)
            expect(game.cast_on_loc('Wind strike', target)).to_be(False)
            expect(game.cast_on_ground_item('Wind strike', target)).to_be(False)
            expect(target.interact('missing')).to_be(False)
            loc = Loc()
            loc._x, loc._z, loc._plane, loc._ops = 3003, 3001, 0, ['Open']
            expect(loc.interact_via([(3003, 3001)], 'Open')).to_be(False)
        assert allowed(dest), 'guard check 40'
        expect(allowed(Tile(3003, 3001, 1))).to_be(False)
        expect(allowed(dest, points=[(3200, 3000)])).to_be(False)
        expect(path_allowed([])).to_be(True)
        rejected = False
        try:
            path_allowed([(1, 2), (3,)])
        except TypeError:
            rejected = True
        expect(rejected).to_be(True)
        spy_on(_core, 'find_path', lambda x, z: None)
        expect(allowed(dest)).to_be(False)
    def interrupted():
        raise ValueError('cancelled walk')
        yield
    guard = SceneWalkGuard(lambda *args: False)
    try:
        yield from guard.run(interrupted())
    except ValueError:
        pass
    assert allowed(dest), 'guard released after a failed walk'
    result = yield from guard.run(reply(True))
    expect(result).to_be(True)
    guard.close()
    expect(allowed(dest)).to_be(True)


test('scoped scene guards cover walks, interactions and item use and unwind after cancellation', scoped_scene_walks)


def hero_owned_combat_kit():
    from rs2004.quests.defs.heroquest.feather import combat_kit_step
    from rs2004.quests.engine.types import QuestSnapshot
    spy_on(skills, 'level', lambda name: 40)
    spy_on(quests, 'status', lambda name: 'complete')
    for item_id, name in [(1113, 'Rune chainbody'), (1333, 'Rune scimitar')]:
        held = QuestSnapshot(inv_ids={item_id: 1}, attack=40, defence=40, bank_known=True)
        expect(combat_kit_step(held).kind).to_be('equip')
        expect(combat_kit_step(held).item).to_be(name)
        banked = QuestSnapshot(bank_ids={item_id: 1}, attack=40, defence=40, bank_known=True)
        expect(combat_kit_step(banked).kind).to_be('withdraw')
        expect(combat_kit_step(banked).items[0]['id']).to_be(item_id)
    beginner = QuestSnapshot(attack=1, defence=1, bank_known=True)
    expect(combat_kit_step(beginner).name).to_contain('Iron scimitar')


test('Heroes equips or withdraws owned melee gear and buys only a usable weapon when none is owned', hero_owned_combat_kit)


def dragon_pickaxe_bank_acknowledgement():
    from rs2004.quests.defs.dragonslayer import supplies
    from rs2004.quests.engine.types import QuestSnapshot
    for mode in ['ready', 'open', 'snapshot', 'withdraw']:
        state = Fake(held=False, closed=0)
        spy_on(skills, 'effective', lambda name: 41)
        spy_on(skills, 'level', lambda name: 40)
        spy_on(inventory, 'count_by_id', lambda item_id: 1 if state.held and item_id == 1275 else 0)
        spy_on(equipment, 'contains', lambda name: False)
        spy_on(bank, 'ready', lambda: True)
        spy_on(bank, 'count_by_id', lambda item_id: 1 if item_id == 1275 else 0)
        spy_on(bank, 'wait_ready', lambda: reply(mode != 'snapshot'))
        patch(supplies, 'open_bank_leg', lambda *args: reply(mode != 'open'))
        def withdraw(item_id, count):
            expect(item_id).to_be(1275)
            state.held = mode != 'withdraw'
            return state.held
            yield
        def close():
            state.closed += 1
            return True
            yield
        spy_on(bank, 'withdraw_x_by_id', withdraw)
        spy_on(bank, 'close', close)
        snap = QuestSnapshot(bank_ids={1275: 1}, bank_known=True, mining=41)
        ready = yield from supplies.ensure_pickaxe(lambda message: None, snap)
        expect(ready).to_be(mode == 'ready')
        expect(state.held).to_be(mode == 'ready')
        expect(state.closed).to_be(1 if mode in ['ready', 'withdraw'] else 0)


test('Dragon Slayer retrieves the best banked mining tool and stops after each missing acknowledgement', dragon_pickaxe_bank_acknowledgement)


def lighthouse_supply_retreats():
    from rs2004.quests.defs.horror import dungeon
    from rs2004.quests.defs.horror.areas import HD_TILE
    routes = [
        (HD_TILE.CAVERN_LANDING, HD_TILE.WALL_NORTH, 4413),
        (HD_TILE.WALL_NORTH, HD_TILE.WALL_SOUTH, 4546),
        (HD_TILE.BASEMENT_LADDER, HD_TILE.QUEST_LIGHTHOUSE_L0, 4412),
        (HD_TILE.QUEST_STAIRS_L1, HD_TILE.QUEST_LIGHTHOUSE_L0, None),
        (HD_TILE.QUEST_STAIRS_L2, HD_TILE.QUEST_STAIRS_L1, None),
        (HD_TILE.REAL_STAIRS_L2, Tile(2506, 3640, 1), None),
        (HD_TILE.QUEST_LIGHTHOUSE_L0, HD_TILE.LIGHTHOUSE_DOOR, None),
    ]
    state = Fake(here=None, progress=True, expected_id=None, destination=None)
    spy_on(game, 'tile', lambda: state.here)
    spy_on(traversal, 'walk_resilient', lambda *args, **kwargs: reply(True))
    def cross(name, op, near, expect_arrival, **options):
        expect(options.get('id')).to_be(state.expected_id)
        if state.progress:
            state.here = state.destination
        return 'done'
        yield
    spy_on(dungeon.reach, 'loc_op', cross)
    expect_value = yield from dungeon.leave_for_supplies(lambda message: None)
    expect(expect_value).to_be(False)
    for start, destination, expected_id in routes:
        for progress in [True, False]:
            state.here, state.destination = start, destination
            state.expected_id, state.progress = expected_id, progress
            arrived = yield from dungeon.leave_for_supplies(lambda message: None)
            expect(arrived).to_be(progress)
    state.here = HD_TILE.QUEST_LIGHTHOUSE_L0
    spy_on(traversal, 'walk_resilient', lambda *args, **kwargs: reply(False))
    arrived = yield from dungeon.leave_for_supplies(lambda message: None)
    expect(arrived).to_be(False)


test('lighthouse restocking leaves each sealed floor only after its actual crossing arrives', lighthouse_supply_retreats)


def prayer_kit_without_bar():
    from rs2004.quests.defs.horror.supplies import prayer_kit
    from rs2004.quests.engine.types import QuestSnapshot
    spy_on(skills, 'level', lambda name: 1)
    expect(prayer_kit(QuestSnapshot(prayer=None), False)).to_be_null()
    expect(prayer_kit(QuestSnapshot(prayer=1, magic=1), False)).to_be_null()


test('lighthouse prayer planning waits for a known bar and skips protection unavailable at the actual level', prayer_kit_without_bar)


def regicide_owned_supplies():
    from rs2004.quests.defs.regicide import supplies
    from rs2004.quests.defs.regicide.areas import RG_ITEM
    from rs2004.quests.engine.types import QuestSnapshot
    snap = QuestSnapshot(inv_ids={RG_ITEM.COAL.id: 12}, bank_known=True, mining=41, attack=40)
    expect(supplies.from_bank(snap, RG_ITEM.COAL, 12)).to_be_null()
    snap.inv_ids = {}
    snap.bank_known = False
    expect(supplies.from_bank(snap, RG_ITEM.COAL, 12).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_ids = {1275: 1}
    pick_kit = [entry for entry in supplies.KIT if entry.item.id == RG_ITEM.PICKAXE.id]
    expect(supplies.source_kit(snap, pick_kit).items[0]['id']).to_be(1275)
    expect(supplies.source_coal(snap).items[0]['id']).to_be(1275)
    snap.bank_ids = {RG_ITEM.COAL.id: 12}
    expect(supplies.source_coal(snap).items[0]['qty']).to_be(12)
    snap.bank_coins = 0
    expect(supplies.buy_or_wait(snap, Record({'item': 'Rope', 'est_gp': 100})).kind).to_be('wait')
    expect(len(supplies.kit_shortfall(snap)) > 0).to_be(True)


test('Regicide draws owned coal and the strongest banked pick before shopping and scans unknown stock', regicide_owned_supplies)

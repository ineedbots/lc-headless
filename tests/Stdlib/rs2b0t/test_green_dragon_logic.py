"""rs2b0t's test/scripts/GreenDragon/GreenDragonLogic.test.ts (MIT, see thirdparty/rs2b0t), on spec.py's describe,
test and expect."""

from rs2004.catalogs import Record
from bots.greendragon.logic import WILDY_MIN_Z, LootFilter, escape_needed, gear_candidates, gear_to_keep, in_wilderness, is_clue_like
from bots.greendragon.logic import is_grind_foreign, pack_forces_bank, slot_freeing_action, under_player_attack, wants_ground_item

# trail_clue_hard_sextant001 and its casket.
HARD_CLUE = 2723
HARD_CASKET = 2724

DRAGON_LOOT = set(['dragon bones', 'dragonhide', 'herb'])


def filter(loot_set=None, bank_common=True, solve_clues=True, bury_bones=False, bone_name=None):
    return LootFilter(loot_set if loot_set is not None else DRAGON_LOOT, bank_common, solve_clues, bury_bones, bone_name)


def item(id, name):
    return Record({'id': id, 'name': name})


def slots(pack_full=True, loot_present=True, food_count=25, food_reserve=4, hp_fraction=0.6, loot_stacks_into_pack=False):
    return slot_freeing_action(pack_full, loot_present, food_count, food_reserve, hp_fraction, loot_stacks_into_pack)


def esc(threat=False, hp_fraction=0.1, panic_hp=0.3, has_food=False, at_bank=False):
    return escape_needed(threat, hp_fraction, panic_hp, has_food, at_bank)


describe('in_wilderness', lambda: [
    test('the ditch row itself is not wilderness', lambda: expect(in_wilderness(WILDY_MIN_Z)).to_be(False)),
    test('one row north is', lambda: expect(in_wilderness(WILDY_MIN_Z + 1)).to_be(True)),
    test('the dragon field is, the Edgeville bank is not', lambda: [expect(in_wilderness(3814)).to_be(True), expect(in_wilderness(3493)).to_be(False)]),
])

describe('under_player_attack', lambda: [
    test('retaliating at a player in the wilderness is an attack', lambda: expect(under_player_attack(3814, True)).to_be(True)),
    test('fighting only dragons is not', lambda: expect(under_player_attack(3814, False)).to_be(False)),
    test('players in Varrock on a clue trail are not', lambda: expect(under_player_attack(3424, True)).to_be(False)),
    test('an unknown position is never an attack', lambda: expect(under_player_attack(None, True)).to_be(False)),
])

ARMOUR = ['Rune platebody', 'Rune platelegs', 'Rune full helm']

describe('gear_candidates', lambda: [
    test('armour worn at start is kept and re-equipped, not just the weapon and shield', lambda: expect(gear_candidates('Rune scimitar', 'Dragonfire shield', ARMOUR)).to_equal(
        ['Rune scimitar', 'Dragonfire shield', 'Rune platebody', 'Rune platelegs', 'Rune full helm'])),
    test('the configured weapon and shield are not duplicated when also worn at start', lambda: expect(gear_candidates('Rune scimitar', 'Dragonfire shield', ['rune scimitar', 'Rune platebody'])).to_equal(
        ['Rune scimitar', 'Dragonfire shield', 'Rune platebody'])),
    test('an empty weapon or shield slot contributes nothing', lambda: [
        expect(gear_candidates('', '', ARMOUR)).to_equal(ARMOUR),
        expect(gear_candidates('', '', [])).to_equal([]),
    ]),
])

HELM = 'Adamant full helm'
KIT = ['Rune scimitar', 'Anti-dragon shield', HELM]


def worn(*names):
    return lambda n: len([w for w in names if w.lower() == n.lower()]) > 0


describe('gear_to_keep', lambda: [
    test('gear that is already on needs no keep slot', lambda: expect(gear_to_keep(KIT, worn(*KIT))).to_equal([])),
    test('gear stripped into the pack is kept so it can be re-equipped', lambda: expect(gear_to_keep(KIT, worn('Rune scimitar', 'Anti-dragon shield'))).to_equal([HELM])),
    test('a looted duplicate of worn armour still banks', lambda: expect(deposit_all_except(
        gear_to_keep(gear_candidates('Rune scimitar', 'Anti-dragon shield', [HELM]), worn(*KIT)))(HELM)).to_be(True)),
    test('the stripped original is not banked out from under the re-equip', lambda: expect(deposit_all_except(
        gear_to_keep(gear_candidates('Rune scimitar', 'Anti-dragon shield', [HELM]), worn('Rune scimitar')))(HELM)).to_be(False)),
])

describe('is_clue_like', lambda: [
    test('a hard clue scroll and its casket both match', lambda: [expect(is_clue_like(HARD_CLUE)).to_be(True), expect(is_clue_like(HARD_CASKET)).to_be(True)]),
    test('dragon loot does not', lambda: expect(is_clue_like(536)).to_be(False)),
])


def burying_bones():
    no_bones = filter(loot_set=set(['dragonhide']))
    expect(wants_ground_item(item(536, 'Dragon bones'), no_bones)).to_be(False)
    expect(wants_ground_item(item(536, 'Dragon bones'), filter(loot_set=set(['dragonhide']), bury_bones=True, bone_name='Dragon bones'))).to_be(True)


describe('wants_ground_item', lambda: [
    test('takes loot named in the loot set', lambda: expect(wants_ground_item(item(536, 'Dragon bones'), filter())).to_be(True)),
    test('ignores loot the user unchecked', lambda: expect(wants_ground_item(item(1753, 'Dragon spear'), filter())).to_be(False)),
    test('takes a clue even though it is absent from the loot set', lambda: expect(wants_ground_item(item(HARD_CLUE, 'Clue scroll'), filter())).to_be(True)),
    test('leaves the clue when clue solving is off', lambda: expect(wants_ground_item(item(HARD_CLUE, 'Clue scroll'), filter(solve_clues=False))).to_be(False)),
    test('an emptied loot set still takes clues', lambda: [
        expect(wants_ground_item(item(HARD_CLUE, 'Clue scroll'), filter(loot_set=set(), bank_common=False))).to_be(True),
        expect(wants_ground_item(item(536, 'Dragon bones'), filter(loot_set=set(), bank_common=False))).to_be(False),
    ]),
    test('common junk follows its own toggle', lambda: [
        expect(wants_ground_item(item(1623, 'Uncut sapphire'), filter())).to_be(True),
        expect(wants_ground_item(item(1623, 'Uncut sapphire'), filter(bank_common=False))).to_be(False),
    ]),
    test('an unnamed ground item is never taken', lambda: expect(wants_ground_item(item(4242, None), filter())).to_be(False)),
    test('burying forces bones to be looted even when unchecked', burying_bones),
    test('burying does not drag in bones the bot was not told to bury', lambda: expect(wants_ground_item(item(526, 'Bones'),
        filter(loot_set=set(), bank_common=False, bury_bones=True, bone_name='Dragon bones'))).to_be(False)),
])

describe('escape_needed', lambda: [
    test('flees when starving and hurt out in the field', lambda: expect(esc()).to_be(True)),
    test('stops once it reaches the bank — otherwise it re-walks forever', lambda: expect(esc(at_bank=True)).to_be(False)),
    test('a threat still overrides, even at the bank', lambda: expect(esc(threat=True, at_bank=True)).to_be(True)),
    test('food in the pack means eat, not flee', lambda: expect(esc(has_food=True)).to_be(False)),
    test('healthy and foodless is not a panic', lambda: expect(esc(hp_fraction=0.9)).to_be(False)),
])

describe('pack_forces_bank', lambda: [
    test('a pack full of food is NOT a reason to bank — it gets eaten', lambda: expect(pack_forces_bank(True, 25, 4)).to_be(False)),
    test('banks once the food is down to the reserve and cannot free a slot', lambda: [
        expect(pack_forces_bank(True, 4, 4)).to_be(True),
        expect(pack_forces_bank(True, 0, 4)).to_be(True),
    ]),
    test('a pack with room never forces a bank', lambda: expect(pack_forces_bank(False, 0, 4)).to_be(False)),
])

KEEP = set(['lobster', 'rune scimitar', 'dragonfire shield'])


def foreign(id, name):
    return is_grind_foreign(item(id, name), KEEP, filter())


describe('is_grind_foreign', lambda: [
    test('trail kit left over from a clue is foreign', lambda: [expect(foreign(9001, n)).to_be(True) for n in ['Spade', 'Sextant', 'Watch', 'Chart']]),
    test('grind gear and food are not foreign', lambda: [expect(foreign(1333, 'Rune scimitar')).to_be(False), expect(foreign(379, 'Lobster')).to_be(False)]),
    test('intended loot is not foreign', lambda: [expect(foreign(536, 'Dragon bones')).to_be(False), expect(foreign(1623, 'Uncut sapphire')).to_be(False)]),
    test('a clue is never foreign — SolveClue owns it', lambda: [expect(foreign(HARD_CLUE, 'Clue scroll')).to_be(False), expect(foreign(HARD_CASKET, 'Casket')).to_be(False)]),
    test('an unnamed item is never foreign', lambda: expect(foreign(9001, None)).to_be(False)),
])

describe('slot_freeing_action', lambda: [
    test('eats when the heal is not wasted', lambda: expect(slots(hp_fraction=0.6)).to_be('eat')),
    test('drops at full hp rather than eating for nothing', lambda: expect(slots(hp_fraction=1)).to_be('drop')),
    test('the 25-lobster case frees a slot instead of banking', lambda: expect(slots(food_count=25, hp_fraction=1)).to_be('drop')),
    test('does nothing when the pack has room', lambda: expect(slots(pack_full=False)).to_be('none')),
    test('does nothing when there is no loot to make room for', lambda: expect(slots(loot_present=False)).to_be('none')),
    test('never digs into the reserve', lambda: [
        expect(slots(food_count=5, food_reserve=4)).to_be('eat'),
        expect(slots(food_count=4, food_reserve=4)).to_be('none'),
        expect(slots(food_count=3, food_reserve=4)).to_be('none'),
    ]),
    test('a zero reserve still needs one food to spend', lambda: [
        expect(slots(food_count=1, food_reserve=0)).to_be('eat'),
        expect(slots(food_count=0, food_reserve=0)).to_be('none'),
    ]),
    test('does not burn food for loot that stacks into the pack', lambda: expect(slots(loot_stacks_into_pack=True)).to_be('none')),
])
def red_dragon_spacing():
    from bots.greendragon.red_dragons import safe_red_walk, red_target, red_retreat_tile
    from rs2004.hunting.logic import gap_to
    from rs2004.navigation import reachability
    def dragon(index, x, z, targets=False):
        return Fake(index=index, size=3, network_tile=lambda: Tile(x, z, 0), targets_me=lambda: targets)
    here = Tile(0, 0, 0)
    first = dragon(1, 10, 10)
    second = dragon(2, 40, 40)
    expect(safe_red_walk(here, Tile(2, 2, 1), [first])).to_be(False)
    expect(safe_red_walk(here, Tile(8, 8, 0), [first, second], first)).to_be(True)
    expect(red_target(here, [second, first], [first, second])).to_be(first)
    second = dragon(2, 12, 10)
    expect(safe_red_walk(here, Tile(8, 8, 0), [first, second], first)).to_be(False)
    expect(red_target(here, [first, second], [first, second])).to_be_null()
    attacker = dragon(3, 10, 10, True)
    expect(red_target(here, [attacker], [attacker, second])).to_be(attacker)
    expect(red_target(here, [first], [attacker, first])).to_be_null()
    spy_on(reachability, 'can_step', lambda start, end: True)
    retreat = red_retreat_tile(Tile(8, 8, 0), [first])
    expect(gap_to(retreat, first.network_tile(), first.size)).to_be_greater_than(gap_to(Tile(8, 8, 0), first.network_tile(), first.size))
    expect(red_retreat_tile(here, [])).to_be_null()


test('red-dragon selection avoids overlapping aggro and retreat increases clearance', red_dragon_spacing)


def red_armour_gates():
    from bots.greendragon.armour import armour_groups
    expect(all([not group.candidates for group in armour_groups(29, False)])).to_be(True)
    for group in armour_groups(30, False):
        expect(len(group.candidates)).to_be_greater_than(0)
        expect(all([piece.level <= 30 for piece in group.candidates])).to_be(True)
    groups = armour_groups(40, False)
    expect(any([piece.id == 1127 for piece in groups[1].candidates])).to_be(False)
    expect(any([piece.id == 1127 for piece in armour_groups(40, True)[1].candidates])).to_be(True)


test('red-dragon armour requires adamant and gates rune platebodies on Dragon Slayer', red_armour_gates)


def missing_shield_banks():
    import bots.green_dragon as dragons
    bot = Fake(target='Green dragon', under_attack=lambda: False, needs_resupply=lambda: False,
               foreign_kit=lambda: [], food_count=lambda: 20, food_reserve=4)
    spy_on(dragons, 'dragon_shield_worn', returns=False)
    task = dragons.BankRun(bot)
    expect(task.validate()).to_be(True)
    bot.target = 'Red dragon'
    expect(task.validate()).to_be(True)
    bot.under_attack = lambda: True
    expect(task.validate()).to_be(False)


test('a missing dragonfire shield triggers resupply for both Wilderness targets outside combat', missing_shield_banks)


def spider_route_guard():
    from bots.greendragon import field_route as route
    spy_on(route, 'dragon_shield_worn', returns=True)
    outside = Tile(3132, 3735, 0)
    expect(route.safe_field_click(outside, [outside, outside.translate(1, 0)], False)).to_be(True)
    expect(route.safe_field_click(outside, [outside, outside.translate(2, 0)], False)).to_be(False)
    inside = Tile(3135, 3735, 0)
    expect(route.safe_field_click(inside, [inside, inside.translate(-1, 0), outside], False)).to_be(True)
    expect(route.safe_field_click(inside, [inside, inside.translate(1, 0)], False)).to_be(False)
    expect(route.safe_field_click(outside, [outside, outside.translate(1, 0)], True)).to_be(True)
    expect(route.safe_field_click(outside, [outside, outside.translate(1, 0), outside.translate(2, 0)], True)).to_be(False)
    upstairs = Tile(3135, 3735, 1)
    expect(route.safe_field_click(upstairs, [upstairs], False)).to_be(True)
    spy_on(route, 'dragon_shield_worn', returns=False)
    expect(route.safe_field_click(outside, [outside], False)).to_be(False)


test('red-field clicks stay outside spider zones and permit retreat without moving deeper', spider_route_guard)


class CannonQuery:
    def __init__(self, values):
        self.values = values

    def where(self, predicate):
        self.values = [value for value in self.values if predicate(value)]
        return self

    def name(self, name):
        return self

    def results(self):
        return self.values

    def first(self):
        return (self.values or [None])[0]


class CannonWorld:
    def __init__(self):
        from bots.greendragon import red_cannon
        self.module = red_cannon
        self.anchor = Tile(3216, 3820, 0)
        self.position = self.anchor
        self.stock = {name: 1 for name in red_cannon.PARTS}
        self.stock[red_cannon.AMMO] = 200
        self.pack = {}
        self.saved = None
        self.locs = []
        self.logs = []
        self.fired = 0
        self.world = 1

    def save(self, namespace, key, value):
        self.saved = value

    def place(self, op):
        assert op == 'Set-up'
        self.pack[self.module.PARTS[0]] -= 1
        self.locs = [Fake(id=7, tile=lambda: self.anchor.translate(-1, -1), interact=self.fire)]
        return True

    def fire(self, op):
        assert op == 'Fire'
        self.fired += 1
        return True

    def use(self, name, loc):
        if name == self.module.AMMO:
            self.pack[name] -= 30
        else:
            self.pack[name] -= 1
            loc.id = self.module.STAGES[self.module.STAGES.index(loc.id) + 1]
        return True

    def item(self, name):
        if self.pack.get(name, 0) == 0:
            return None
        return Fake(interact=self.place, use_on=lambda loc: self.use(name, loc))

    def withdraw(self, name, target):
        count = min(max(0, target - self.pack.get(name, 0)), self.stock.get(name, 0))
        self.pack[name] = self.pack.get(name, 0) + count
        self.stock[name] = self.stock.get(name, 0) - count
        return count
        yield

    def install(self):
        spy_on(game, 'my_name', lambda: 'Cannon owner')
        spy_on(game, 'tile', lambda: self.position)
        spy_on(game, 'scene_ready', lambda: True)
        spy_on(self.module.settings_store, 'saved', lambda *args: self.saved)
        spy_on(self.module.settings_store, 'save', self.save)
        spy_on(inventory, 'count', lambda name: self.pack.get(name, 0))
        spy_on(inventory, 'contains', lambda name: self.pack.get(name, 0) > 0)
        spy_on(inventory, 'first', self.item)
        spy_on(inventory, 'free', lambda: 28 - len(self.pack))
        spy_on(bank, 'count', lambda name: self.stock.get(name, 0))
        spy_on(locs, 'query', lambda: CannonQuery(list(self.locs)))
        spy_on(execution, 'delay_until', lambda predicate, *args: cannon_reply(predicate()))


def cannon_reply(value):
    return value
    yield


def cannon_lifecycle():
    from bots.greendragon.red_cannon import RedCannon, PARTS, AMMO
    world = CannonWorld()
    world.install()
    cannon = RedCannon(world.anchor, 1, world.logs.append)
    stocked = yield from cannon.stock(200, world.withdraw)
    expect(stocked).to_be(True)
    cannon.setup_tile = world.anchor
    yield from cannon.service()
    expect(world.saved['stage']).to_be(0)
    expect(world.saved['world']).to_be(1)
    for step in range(4):
        yield from cannon.service()
    expect(world.saved['stage']).to_be(4)
    expect(cannon.group_combat()).to_be(True)
    expect(cannon.loaded).to_be(True)
    yield from cannon.service()
    expect(world.fired).to_be(1)
    expect(cannon.parts_needed()).to_equal([])
    expect(cannon.needs_bank()).to_be(False)
    cannon.message('Your cannon is out of ammo!')
    expect(cannon.loaded).to_be(False)
    expect(cannon.needs_service()).to_be(True)
    cannon.message('The cannon is already full of ammo.')
    expect(cannon.loaded).to_be(True)
    cannon.message('Your cannon has decayed!')
    expect(cannon.needs_reclaim()).to_be(True)
    expect(cannon.needs_bank()).to_be(True)
    expect(cannon.group_combat()).to_be(False)
    resumed = RedCannon(world.anchor, 2, world.logs.append)
    expect(resumed.needs_reclaim()).to_be(True)
    world.saved['decayed'] = False
    rejected = False
    try:
        RedCannon(world.anchor, 2, world.logs.append)
    except RuntimeError:
        rejected = True
    expect(rejected).to_be(True)
    world.saved['stage'] = 5
    rejected = False
    try:
        RedCannon(world.anchor, 1, world.logs.append)
    except RuntimeError:
        rejected = True
    expect(rejected).to_be(True)


test('red cannon assembles, loads and fires with persisted ownership and decay recovery state', cannon_lifecycle)


def cannon_reclaim():
    from bots.greendragon.red_cannon import RedCannon, PARTS
    world = CannonWorld()
    world.install()
    world.stock = {world.module.AMMO: 200}
    cannon = RedCannon(world.anchor, 1, world.logs.append)
    spy_on(bank, 'close', lambda: cannon_reply(True))
    spy_on(world.module, 'goto_npc', lambda *args: cannon_reply(True))
    def reclaim(*args):
        for part in PARTS:
            world.pack[part] = 1
        return True
        yield
    spy_on(world.module, 'talk_strict', reclaim)
    stocked = yield from cannon.stock(200, world.withdraw)
    expect(stocked).to_be(False)
    expect(cannon.after_claim).to_be(True)
    expect(cannon.needs_bank()).to_be(True)
    stocked = yield from cannon.stock(200, world.withdraw)
    expect(stocked).to_be(True)
    expect(cannon.after_claim).to_be(False)
    cannon.decay()
    world.pack = {}
    spy_on(world.module, 'talk_strict', lambda *args: cannon_reply(True))
    stocked = yield from cannon.stock(200, world.withdraw)
    expect(stocked).to_be(False)
    stopped = False
    try:
        yield from cannon.stock(200, world.withdraw)
    except RuntimeError:
        stopped = True
    expect(stopped).to_be(True)


test('cannon reclaim verifies returned parts and bounds retries when Nulodion returns nothing', cannon_reclaim)


def red_field_retry():
    from bots.greendragon import field_route as route
    from rs2004.scene_walk_guard import SceneWalkGuard, allowed
    state = Fake(attempts=0, land=False, shield=True, here=Tile(3000, 3000, 0))
    anchor = Tile(3216, 3820, 0)
    logs = []
    def walk(dest, **options):
        state.attempts += 1
        expect(options['policy']['deny_transport_names']).to_equal(['Spirit Tree'])
        expect(options['avoid_zones']).to_equal(route.SPIDER_ZONES)
        if state.land:
            state.here = dest
        return True
        yield
    spy_on(traversal, 'walk_to', walk)
    spy_on(execution, 'delay_ticks', lambda ticks: cannon_reply(True))
    spy_on(game, 'tile', lambda: state.here)
    spy_on(event_signal, 'pending', lambda: False)
    spy_on(route, 'dragon_shield_worn', lambda: state.shield)
    guard = SceneWalkGuard(route.safe_field_click)
    arrived = yield from route.walk_to_red_field(anchor, logs.append, guard)
    expect(arrived).to_be(False)
    expect(state.attempts).to_be(3)
    expect(len(logs)).to_be(3)
    expect(allowed(anchor)).to_be(True)
    state.land = True
    arrived = yield from route.walk_to_red_field(anchor, logs.append, guard)
    expect(arrived).to_be(True)
    state.shield = False
    arrived = yield from route.walk_to_red_field(anchor, logs.append, guard)
    expect(arrived).to_be(False)
    expect(state.attempts).to_be(4)


test('red-field routes bound retries, reject closest-point success and require the shield before each attempt', red_field_retry)

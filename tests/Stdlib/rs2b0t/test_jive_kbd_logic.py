"""rs2b0t's test/scripts/JiveKBD: logic.test.ts, settings.test.ts and sites.test.ts (MIT, see thirdparty/rs2b0t), on
spec.py's describe, test and expect. The escape teleport's catalog check is in nav/, beside the walker's data, and
sites.test.ts's pack-gated derivation needs rs2b0t's own tools."""

from rs2004.catalogs import drop_db
from bots.jivekbd.logic import ANTIPOISON_DOSES, DOSE_MARGIN_TICKS, IMMUNE_TICKS, POISONED, dose_due, dose_to_drink
from bots.jivekbd.sites import KBD_LAIR, KBD_ROUTE, KBD_SITES, SITE_OPTIONS, site_for
from bots.jive_kbd import SETTINGS, site_tile


def poisoned(text):
    return POISONED in text.lower()


HELD = {'Superantipoison(4)': 1, 'Superantipoison(2)': 1}

describe('POISONED', lambda: [
    test('matches the poisoning line whatever the case', lambda: [
        expect(poisoned('You have been poisoned!')).to_be(True),
        expect(poisoned('you have been poisoned!')).to_be(True),
    ]),
    test('ignores the cure and the shield lines', lambda: [
        expect(poisoned('You drink some of your antipoison potion.')).to_be(False),
        expect(poisoned("Your shield absorbs most of the dragon's toxic breath!")).to_be(False),
    ]),
])

describe('dose_due', lambda: [
    test('owed when nothing has been drunk', lambda: expect(dose_due(None, 1000)).to_be(True)),
    test('not owed inside the immunity window less the margin', lambda: expect(dose_due(1000, 1000 + IMMUNE_TICKS - DOSE_MARGIN_TICKS - 1)).to_be(False)),
    test('owed once the margin is reached', lambda: expect(dose_due(1000, 1000 + IMMUNE_TICKS - DOSE_MARGIN_TICKS)).to_be(True)),
])

describe('dose_to_drink', lambda: [
    test('drinks the smallest flask held first', lambda: expect(dose_to_drink(lambda n: HELD.get(n, 0))).to_be('Superantipoison(2)')),
    test('null with no dose in the pack', lambda: expect(dose_to_drink(lambda n: 0)).to_be_null()),
])

LOOT = SETTINGS['loot']

describe('JiveKBD loot defaults', lambda: [
    test('the options are the King Black Dragon table and every row starts ticked', lambda: [
        expect(LOOT.options).to_equal(drop_db()['King black dragon']),
        expect(LOOT.default).to_equal(LOOT.options),
        expect(LOOT.options).to_contain('Dragon bones'),
        expect(LOOT.options).to_contain('Dragon med helm'),
        expect(LOOT.options).to_contain('Rune longsword'),
    ]),
])

describe('JiveKBD protected combat styles', lambda: [
    test('mage remains the default and melee keeps the shield slot free', lambda: [
        expect(SETTINGS['staff'].default).to_be('Staff of fire'),
        expect(SETTINGS['spell'].default).to_be('Fire Strike'),
        expect(SETTINGS['combat_style'].default).to_be('mage'),
        expect(SETTINGS['combat_style'].options).to_equal(['mage', 'melee']),
        expect(SETTINGS['weapon'].default).to_be('Rune scimitar'),
    ] + [expect(key in SETTINGS).to_be(False) for key in ['bow', 'ammo', 'range_style', 'ammo_withdraw',
                                                       'use_potions', 'bury_bones', 'solve_clues']]),
    test('one antipoison flask a trip by default, never none', lambda: [
        expect(SETTINGS['doses_withdraw'].default).to_be(1),
        expect(SETTINGS['doses_withdraw'].min).to_be(1),
    ]),
])


def kbd_reply(value):
    return value
    yield


def kbd_style_preparation():
    from bots.jive_kbd import BOT
    from rs2004.activity import ScriptActivity
    spy_on(game, 'ingame', lambda: True)
    spy_on(game, 'tile', lambda: KBD_LAIR.bank)
    spy_on(game, 'world', lambda: 2)
    spy_on(skills, 'level', lambda name: 90)
    spy_on(skills, 'xp', lambda name: 0)
    spy_on(inventory, 'items', lambda: [])
    spy_on(equipment, 'items', lambda: [])
    spy_on(bank, 'items', lambda: [Fake(id=181, name='Superantipoison(3)', count=1, noted=False)])
    spy_on(bank, 'wait_ready', lambda: kbd_reply(True))
    spy_on(bank, 'backpack_ready', lambda **kwargs: kbd_reply(True))
    spy_on(quests, 'status', lambda name: 'complete')
    spy_on(execution, 'delay_until', lambda predicate, *args: kbd_reply(predicate()))
    spy_on(event_signal, 'pending', lambda: False)
    for style in ['mage', 'melee']:
        runner = ScriptActivity(lambda message: None)
        yield from runner.start(BOT, {'combat_style': style, 'antifire_flasks': 0, 'leave_via': 'walk'})
        expect(runner.outcome).to_be_null()
        bot = runner.child
        expect(bot.style()).to_be(style)
        expect(bot.weapon).to_be('Staff of fire' if style == 'mage' else 'Rune scimitar')
        expect(bot.leave_by_walk()).to_be(True)
        expect(bot.bank_opts().pack_flasks_first).to_be(True)
        prepared = yield from bot.prepare_supplies()
        expect(prepared).to_be(style == 'mage')
        expect(bot.parked).to_be(style == 'melee')
        if style == 'melee':
            expect(bot.park_reason).to_contain('armour')
        runner.stop()


test('KBD keeps mage defaults, supports protected melee and parks missing melee armour before departure', kbd_style_preparation)


def kbd_antifire_acknowledgement():
    from bots.jive_kbd import JiveKBD, ANTIFIRE_DOSES
    state = Fake(count=1, accept=True)
    name = ANTIFIRE_DOSES[-1]
    def drink(op):
        expect(op).to_be('Drink')
        if state.accept:
            state.count = 0
        return state.accept
    spy_on(inventory, 'count', lambda item: state.count if item == name else 0)
    spy_on(inventory, 'first', lambda item: Fake(interact=drink) if item == name else None)
    spy_on(execution, 'delay_until', lambda predicate, *args: kbd_reply(predicate()))
    spy_on(game, 'tick', lambda: 100)
    bot = JiveKBD()
    bot.bind_log(lambda message: None)
    bot.antifire_until = 0
    drank = yield from bot.sip_antifire()
    expect(drank).to_be(True)
    expect(bot.antifire_until).to_be(700)
    state.count, state.accept = 1, False
    bot.antifire_until = 0
    drank = yield from bot.sip_antifire()
    expect(drank).to_be(False)
    expect(bot.antifire_until).to_be(0)


test('KBD uses the smallest antifire dose and starts protection only after confirmed consumption', kbd_antifire_acknowledgement)

ELSEWHERE = Tile(3200, 3200, 0)


def alcove_defaults():
    expect(SETTINGS['safespot1'].default).to_equal(KBD_LAIR.safespots[0])
    expect(SETTINGS['safespot2'].default).to_equal(KBD_LAIR.safespots[1])
    expect(SETTINGS['bank_tile'].default).to_equal(KBD_LAIR.bank)
    expect(SETTINGS['site'].default).to_be('kbd-lair')
    expect(site_tile(SettingsBag({'safespot1': SETTINGS['safespot1'].default}), 'safespot1', ELSEWHERE)).to_be(ELSEWHERE)


describe('JiveKBD site tiles', lambda: [
    test('the schema default is the alcove, so an untouched setting hands the tile back to the site', alcove_defaults),
    test('a tile moved off the default is the one that applies', lambda: expect(
        site_tile(SettingsBag({'safespot1': Tile(2714, 9830, 0)}), 'safespot1', ELSEWHERE).equals(Tile(2714, 9830, 0))).to_be(True)),
])


def every_option_resolves():
    expect(SITE_OPTIONS).to_equal(['kbd-lair'])
    for key in SITE_OPTIONS:
        expect(site_for(key).key).to_be(key)
    expect(site_for('nope').key).to_be('kbd-lair')
    expect(KBD_SITES['kbd-lair'] is KBD_LAIR).to_be(True)


def inside(x, z, level=0):
    return KBD_LAIR.in_area(Tile(x, z, level))


describe('KBD_SITES', lambda: [
    test('the lair is the only entry and every option resolves', every_option_resolves),
    test('the target is the client display name, lower-case black', lambda: expect(KBD_LAIR.target).to_be('King black dragon')),
    test('the safespots are the two alcove tiles south of the arrival, the lever tile first', lambda: [
        expect([[t.x, t.z, t.level] for t in KBD_LAIR.safespots]).to_equal([[2717, 9801, 0], [2716, 9801, 0]]),
        expect([KBD_LAIR.melee_anchor.x, KBD_LAIR.melee_anchor.z]).to_equal([2714, 9829]),
    ]),
    test('no gate, no key, no approach, and the dragon breathes at the tile', lambda: [
        expect(KBD_LAIR.gate).to_be_null(),
        expect(KBD_LAIR.key_item).to_be_null(),
        expect(KBD_LAIR.approach).to_equal([]),
        expect(KBD_LAIR.ranged_threat).to_be(True),
    ]),
    test('banks at Edgeville and escapes by the Varrock teleport', lambda: [
        expect([KBD_LAIR.bank.x, KBD_LAIR.bank.z]).to_equal([3094, 3493]),
        expect(KBD_LAIR.walk_out.equals(KBD_LAIR.bank)).to_be(True),
        expect(KBD_LAIR.escape_teleport_id).to_be('varrock'),
    ]),
    test('in_area is the 42_153 square on level 0 and nothing else', lambda: [
        expect(inside(2717, 9802)).to_be(True),
        expect(inside(2688, 9792)).to_be(True),
        expect(inside(2751, 9855)).to_be(True),
        expect(inside(2687, 9802)).to_be(False),
        expect(inside(2752, 9802)).to_be(False),
        expect(inside(2717, 9791)).to_be(False),
        expect(inside(2717, 9856)).to_be(False),
        expect(inside(2717, 9802, 1)).to_be(False),
        expect(inside(3067, 10254)).to_be(False),
        expect(KBD_LAIR.in_area(None)).to_be(False),
    ]),
])


def stop(s):
    return [s.tile.x, s.tile.z, s.loc_id, s.op, s.radius]


def on_level_zero():
    route = KBD_ROUTE
    tiles = [route.ladder.tile, route.dungeon_arrival, route.lever.tile, route.lair_arrival, route.out_lever.tile, route.dungeon_return,
             route.up_ladder.tile, route.surface] + KBD_LAIR.safespots + [KBD_LAIR.bank]
    expect(len([t for t in tiles if t.level != 0])).to_be(0)


describe('KBD_ROUTE', lambda: [
    test('the ladder is the Lava Maze one, climbed from beside it', lambda: [
        expect(stop(KBD_ROUTE.ladder)).to_equal([3017, 3849, 1765, 'Climb-down', 1]),
        expect([KBD_ROUTE.dungeon_arrival.x, KBD_ROUTE.dungeon_arrival.z]).to_equal([3069, 10255]),
    ]),
    test('both levers are pulled from their own tile, a straight wall decoration being legal from underfoot alone', lambda: [
        expect(stop(KBD_ROUTE.lever)).to_equal([3067, 10253, 1816, 'Pull', 0]),
        expect(stop(KBD_ROUTE.out_lever)).to_equal([2717, 9801, 1817, 'Pull', 0]),
    ]),
    test('each teleport lands on the tile north of the other lever, and the out-lever sits on the first safespot', lambda: [
        expect([KBD_ROUTE.lair_arrival.x, KBD_ROUTE.lair_arrival.z]).to_equal([2717, 9802]),
        expect([KBD_ROUTE.dungeon_return.x, KBD_ROUTE.dungeon_return.z]).to_equal([3067, 10254]),
        expect(KBD_ROUTE.out_lever.tile.equals(KBD_LAIR.safespots[0])).to_be(True),
    ]),
    test('the ladder up stands beside the dungeon arrival and lands on the surface', lambda: [
        expect(stop(KBD_ROUTE.up_ladder)).to_equal([3069, 10256, 1766, 'Climb-up', 1]),
        expect(KBD_ROUTE.up_ladder.tile.distance_to(KBD_ROUTE.dungeon_arrival)).to_be(1),
        expect([KBD_ROUTE.surface.x, KBD_ROUTE.surface.z]).to_equal([3016, 3849]),
    ]),
    test('in_dungeon is the 47_160 square and excludes the lair and the surface', lambda: [
        expect(KBD_ROUTE.in_dungeon(KBD_ROUTE.dungeon_arrival)).to_be(True),
        expect(KBD_ROUTE.in_dungeon(KBD_ROUTE.lever.tile)).to_be(True),
        expect(KBD_ROUTE.in_dungeon(Tile(3008, 10240, 0))).to_be(True),
        expect(KBD_ROUTE.in_dungeon(Tile(3071, 10303, 0))).to_be(True),
        expect(KBD_ROUTE.in_dungeon(KBD_ROUTE.lair_arrival)).to_be(False),
        expect(KBD_ROUTE.in_dungeon(KBD_ROUTE.ladder.tile)).to_be(False),
        expect(KBD_ROUTE.in_dungeon(None)).to_be(False),
        expect(KBD_LAIR.in_area(KBD_ROUTE.dungeon_arrival)).to_be(False),
    ]),
    test('every tile sits on level 0', on_level_zero),
])

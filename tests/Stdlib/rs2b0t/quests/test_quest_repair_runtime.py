"""Quest supplies and resumed legs verify the recovery decisions added by the upstream port."""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile
from rs2004.quests.engine.types import QuestProgress, QuestSnapshot, quest_step


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def snapshot(**fields):
    snap = QuestSnapshot(journal='in_progress', inv={}, inv_ids={}, bank={}, bank_ids={}, bank_known=True,
                         free_slots=28, worn_ids=set(), tile=Tile(3000, 3000, 0), progress=QuestProgress(),
                         magic=70, prayer=0, prayer_level=70, attack=75, strength=75, defence=75, hitpoints=85)
    for key, value in fields.items():
        setattr(snap, key, value)
    return snap


def horror_prayer():
    from rs2004.quests.defs.horror import prayer, supplies
    expect(prayer.doses_for(100, 0, 43)).to_be(6)
    expect(prayer.doses_for(10, 20, 43)).to_be(0)
    draw = prayer.dose_draw(5, {139: 1, 141: 1, 2434: 1})
    expect([line.id for line in draw.lines]).to_equal([139, 141])
    expect(draw.missing).to_be(0)
    expect(prayer.dose_draw(5, {}).missing).to_be(5)
    expect(prayer.kill_ticks(1, True)).to_be_null()
    expect(prayer.kill_ticks(70, True) < prayer.kill_ticks(70, False)).to_be(True)
    expect(prayer.fight_prayer_need(70, 70, True) > prayer.fight_prayer_need(70, 70, False)).to_be(True)
    expect(prayer.fight_prayer_need(70, 1, True)).to_be(0)
    expect(prayer.should_drink(0, 43)).to_be(True)
    expect(prayer.should_drink(40, 43)).to_be(False)
    expect(prayer.should_top_up_eat(40, 50)).to_be(True)
    snap = snapshot()
    expect(supplies.prayer_kit(snap, True, 70).kind).to_be('wait')
    snap.bank_known = False
    expect(supplies.prayer_kit(snap, True, 70).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_ids = {139: 50}
    expect(supplies.prayer_kit(snap, True, 70).kind).to_be('withdraw')
    snap.inv_ids = {139: 50}
    expect(supplies.prayer_kit(snap, True, 70)).to_be_null()
    snap.inv_ids = {}
    snap.magic = 13
    expect(supplies.prayer_kit(snap, True, 43).kind).to_be('wait')


test('Horror calculates both fights and draws partial prayer flasks before full ones without hiding a shortfall', horror_prayer)


def horror_combat_supplies():
    from rs2004.quests.defs.horror import supplies
    from rs2004.quests.food import quest_food
    stub(quest_food, name='Lobster')
    snap = snapshot(inv={'lobster': 4}, inv_ids={supplies.HD_ID.COINS: 20000}, free_slots=10)
    food = supplies.food_want(snap, 2)
    expect(supplies.kit(snap, food).items).to_equal([{'name': 'Lobster', 'qty': 6}])
    snap.inv['lobster'] = 10
    expect(supplies.kit(snap, supplies.food_want(snap, 2))).to_be_null()
    snap.inv = {'lobster': 4, 'bronze pickaxe': 1, 'hammer': 1}
    step = supplies.make_room(snap, 2)
    expect(step.kind).to_be('deposit')
    expect('hammer' in step.keep).to_be(False)
    expect('pickaxe' in step.keep).to_be(False)
    expect('lobster' in step.keep).to_be(True)
    expect('prayer potion' in step.keep).to_be(True)
    expect(supplies.make_room(snap, 1)).to_be_null()
    snap.inv_ids[139] = 3
    snap.bank_ids = {139: 100}
    expect(supplies.prayer_potions(snap).items).to_equal([{'name': 'Prayer potion(3)', 'qty': 1, 'id': 139}])
    snap.inv_ids[139] = 4
    expect(supplies.prayer_potions(snap)).to_be_null()


test('Horror replaces four travel lobsters with ten and banks spent tools for four prayer bottles', horror_combat_supplies)


def horror_upkeep_target():
    from rs2004.quests.defs.horror import fight
    state = fight.quest_prayer_state
    previous = state.current
    try:
        state.current = Record({'protect': 'melee', 'reserve': 12})
        fight.point_upkeep_at('missiles')
        expect(state.current.protect).to_be('missiles')
        expect(state.current.reserve).to_be(12)
        unchanged = state.current
        fight.point_upkeep_at('missiles')
        expect(state.current is unchanged).to_be(True)
        state.current = None
        fight.point_upkeep_at('melee')
        expect(state.current).to_be_null()
    except Exception:
        state.current = previous
        raise
    state.current = previous


test('Horror redirects shared protection upkeep for the mother while preserving its other settings', horror_upkeep_target)


def recover_supplies():
    import rs2004.quests.defs.seaslug as slug
    import rs2004.quests.defs.witchshouse as witch
    import rs2004.quests.defs.grandtree as tree
    from rs2004.quests.defs.scorpcatcher import supplies as scorpion
    snap = snapshot(bank_known=False)
    expect(slug.source_torch(snap).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank = {'torch': 1}
    expect(slug.source_torch(snap).items[0].name).to_be('Torch')
    snap.bank = {}
    expect(slug.source_torch(snap).shop.npc).to_be('Jiminua')
    snap.stage = slug.SS_STAGE.NEED_KENNITH_PATH
    expect(slug.torch_step(snap).kind).to_be('buy')
    snap.free_slots = 0
    expect(slug.torch_step(snap).kind).to_be('deposit')
    expect(scorpion.food_draw(snap, ['Lobster'], 100)).to_be_null()
    expect(scorpion.taverley_supplies(snap, ['Lobster']).kind).to_be('wait')
    snap.inv = {'lobster': 9}
    snap.bank = {'antipoison(2)': 1}
    expect(scorpion.taverley_supplies(snap, ['Lobster']).items[0].name).to_be('Antipoison(2)')
    snap.tile = Tile(3000, 9700, 0)
    expect(scorpion.taverley_supplies(snap, ['Lobster'])).to_be_null()
    snap = snapshot(inv={'coins': 2000}, bank_known=False)
    snap.magic = 1
    expect(witch.fire_staff(snap)).to_be_null()
    snap.magic = 70
    snap.inv = {}
    expect(witch.fire_staff(snap).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_coins = 2000
    expect(witch.fire_staff(snap).kind).to_be('withdraw')
    spy_on(witch, 'fire_staff', returns=None)
    spy_on(witch, 'prepare_strikes', returns=None)
    spy_on(witch, 'wearing_gloves', returns=True)
    snap.stage = witch.WH_STAGE.FOUND_MAGNET
    snap.progress = None
    snap.inv_ids = {witch.WH_OBJ.DOOR_KEY: 1}
    snap.worn_ids = set([witch.WH_OBJ.GLOVES])
    snap.bank_ids = {witch.WH_OBJ.MAGNET: 1}
    expect(witch.decide(snap).items[0].get('id')).to_be(witch.WH_OBJ.MAGNET)
    snap.bank_known = False
    expect(witch.decide(snap).kind).to_be('scan_bank')
    snap = snapshot(bank_coins=100, bank_known=True)
    expect(tree.karamja_fare(snap).items[0].name).to_be('Coins')
    expect(tree.bank_trip_reason(snap, True, 0)).to_be('the banked Daconia rock')
    snap.free_slots = 0
    expect(tree.bank_trip_reason(snap, False, 0)).to_be('a free slot for the rock')
    snap.bank_known = False
    snap.free_slots = 28
    expect(tree.bank_trip_reason(snap, False, 1)).to_be('a bank read after a round of empty roots')
    expect(tree.daconia_prep(snap, 0).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_ids = {tree.GT_OBJ.DACONIA: 1}
    expect(tree.daconia_prep(snap, 0).items[0].id).to_be(tree.GT_OBJ.DACONIA)


test('missing torches, magnets, antipoison and Daconia recover from known bank stock before repeating world acquisition', recover_supplies)


def fremennik_recovery():
    from rs2004.quests.defs.fremenniktrials import bard, seer, warrior, reveller
    snap = snapshot(free_slots=0)
    expect(bard.stew_room_step(snap).kind).to_be('wait')
    snap.inv_ids = {99999: 1}
    expect(bard.stew_room_step(snap).kind).to_be('deposit')
    expect(bard.fleece_step(snap).kind).to_be('deposit')
    snap.free_slots = 28
    stub(bard, lalli_asked=True)
    expect(bard.fleece_step(snap).name).to_be('take a pet rock from Askeladden')
    snap.inv_ids = {bard.FT_ID.PET_ROCK: 1}
    snap.inv = {'cabbage': 1, 'potato': 1, 'onion': 1}
    expect(bard.fleece_step(snap).name).to_be('cook stone soup and take the golden fleece')
    expect(bard.bard_step(snapshot()).kind).to_be('talk')
    scene = Scene()
    blockers = list(seer.PEER_SPELL_BLOCKERS)
    scene.item(blockers[0], 'Blocked item', actions=['Release All'], effect=lambda op: False)
    expect(run_wait(seer.release_blockers(scene.log))).to_be(False)
    scene.pack = []
    scene.item(blockers[0], 'Blocked item', actions=['Release All'], effect=lambda op: scene.take(blockers[0]))
    expect(run_wait(seer.release_blockers(scene.log))).to_be(True)
    expect(scene.pack).to_equal([])
    expect(warrior.pick_own_koschei([Record({'index': 5, 'face_entity': warrior.PLAYER_FACE_BASE + 1})], 1, -1, -1, set())).to_be(5)
    expect(warrior.koschei_hp_left(1291, 0, 30)).to_be(50)
    expect(warrior.koschei_hp_left(1291, 20, 50)).to_be(20)
    expect(warrior.koschei_turn(1, 5, 5, 50, 1, False)).to_be('eat')
    expect(warrior.koschei_turn(1, 5, 5, 50, 0, False)).to_be('leave')
    snap = snapshot(inv={'coins': 1000}, inv_ids={995: 1000}, progress=QuestProgress(flags=['reveller-started']))
    snap.inv_ids[reveller.FT_ID.LOW_ALCOHOL_KEG] = 1
    snap.inv['beer'] = 1
    tinderbox = spy_on(reveller, 'gather_tinderbox', returns=quest_step('scan_bank'))
    expect(reveller.reveller_step(snap).kind).to_be('scan_bank')
    stub(reveller, firecracker_placed=True)
    tinderbox.mock_return_value(None)
    snap.inv_ids = {reveller.FT_ID.LOW_ALCOHOL_KEG: 1, reveller.FT_ID.BEER_KEG: 1, 590: 1}
    expect(reveller.reveller_step(snap).name).to_be('swap the keg for low alcohol beer')


test('Fremennik recovery makes room for soup, releases unbankable items and preserves Koschei ownership and form health', fremennik_recovery)


def grandtree_charlie():
    from rs2004.quests.defs.grandtree import legs
    scene = Scene(legs.GT_TILE.charlie)
    expect(run_wait(legs.respawn_charlie(scene.log))).to_be(False)
    scene.loc('Ladder', ['Climb-down'], effect=lambda op: False)
    expect(run_wait(legs.respawn_charlie(scene.log))).to_be(False)
    scene.locs = []

    def down(op):
        scene.at = Tile(scene.at.x, scene.at.z, 2)

    scene.loc('Ladder', ['Climb-down'], effect=down)
    expect(run_wait(legs.respawn_charlie(scene.log))).to_be(False)
    scene.at = legs.GT_TILE.charlie

    def up(op):
        scene.at = legs.GT_TILE.charlie
        scene.npc('Charlie', ['Talk-to'])

    scene.loc('Ladder', ['Climb-up'], effect=up)
    expect(run_wait(legs.respawn_charlie(scene.log))).to_be(True)
    spy_on(legs, 'goto_npc', impl=answer(True))
    spy_on(legs, 'talk_through', impl=answer(True))
    expect(run_wait(legs.talk_to_charlie(scene.log))).to_be(True)


test('Grand Tree respawns a missing Charlie by changing floors and verifies his return before talking', grandtree_charlie)


def dragon_second_voyage():
    import rs2004.quests.defs.dragonslayer as dragon
    sea = Tile(3000, 3000, 0)
    spy_on(dragon, 'aboard', impl=lambda tile: tile.level >= 1)
    for level, patched, kit, hired, expected in [[3, False, False, False, 'sail'], [1, False, True, True, 'patch'],
                                               [1, False, False, True, 'ashore'], [1, True, True, True, 'ned-deck'],
                                               [1, True, True, False, 'ashore'], [0, False, False, False, 'rehire'],
                                               [0, False, False, True, 'hull'], [0, False, True, True, 'patch'],
                                               [0, True, False, True, 'ned-deck']]:
        expect(dragon.sail_again_leg(Tile(3000, 3000, level), patched, kit, hired)).to_be(expected)
    leg = spy_on(dragon, 'sail_again_leg', returns='rehire')
    spy_on(dragon, 'hull_errand', returns=None)
    spy_on(dragon, 'gear_up', returns=None)
    expected = {'rehire': 'hire Ned again', 'patch': 'patch the Lady', 'hull': 'patch the Lady',
                'ashore': 'go ashore', 'ned-deck': "down to Ned's deck"}
    for kind, name in expected.items():
        leg.mock_return_value(kind)
        expect(dragon.sail_again(snapshot(), sea).name.startswith(name)).to_be(True)
    leg.mock_return_value('sail')
    expect(dragon.sail_again(snapshot(), sea).kind).to_be('talk')
    scene = Scene(sea)
    spy_on(dragon, 'goto_npc', impl=answer(False))
    expect(run_wait(dragon.rehire_ned(scene.log))).to_be(False)
    spy_on(dragon, 'goto_npc', impl=answer(True))
    spy_on(dragon, 'talk_strict', impl=answer(True))
    expect(run_wait(dragon.rehire_ned(scene.log))).to_be(True)
    scene.at = Tile(3000, 3000, 3)
    expect(run_wait(dragon.climb_to_ned_deck(scene.log))).to_be(True)
    scene.at = sea
    spy_on(dragon, 'go_below_decks', impl=answer(False))
    expect(run_wait(dragon.climb_to_ned_deck(scene.log))).to_be(False)
    spy_on(dragon, 'go_below_decks', impl=answer(True))
    expect(run_wait(dragon.climb_to_ned_deck(scene.log))).to_be(False)


test('a second Crandor voyage distinguishes a repaired hull, rehired Ned and his deck from the cargo hold', dragon_second_voyage)


def ned_and_rests():
    from rs2004.quests.defs.princeali import supplies as prince
    from rs2004.quests.defs.princeali.areas import NED_ROPE
    from rs2004.quests.defs.digsite import supplies as dig
    scene = Scene()
    goto = spy_on(prince, 'goto_npc', impl=answer(False))
    expect(run_wait(prince.ask_ned(NED_ROPE, scene.log))).to_be(False)
    goto.mock_implementation(answer(True))
    talk = spy_on(prince, 'talk_strict', impl=answer(True))
    spy_on(prince, 'drive_dialog', impl=answer(True))
    expect(run_wait(prince.ask_ned(NED_ROPE, scene.log))).to_be(True)
    talk.mock_implementation(answer(False))
    spy_on(prince.chat_dialog, 'options', returns=['So are you going to take me to Crandor?'])
    expect(run_wait(prince.ask_ned(NED_ROPE, scene.log))).to_be(False)
    expect(prince.ned_step(NED_ROPE, 'rope').kind).to_be('wait')
    expect(dig.pocket_resume(50)).to_be(25)
    expect(dig.pocket_rest_ms(10, 10)).to_be_null()
    scene.stats['hitpoints'] = 1
    spy_on(dig.skills, 'level', returns=50)
    expect(run_wait(dig.above_pocket_floor(0, scene.log))).to_be(False)
    expect(run_wait(dig.above_pocket_floor(scene.clock + 1000, scene.log))).to_be(False)

    def eat(*args):
        scene.stats['hitpoints'] = 50
        yield

    spy_on(dig.sustain, 'run', impl=eat)
    expect(run_wait(dig.above_pocket_floor(scene.clock + 1000, scene.log))).to_be(True)


test('Ned voyage dialogue is distinguished from rope requests and exhausted pickpocket rests never wait forever', ned_and_rests)


def basement_recovery():
    from rs2004.quests.defs.ernest import basement, escape
    scene = Scene()
    scene.walk_ok = False
    expect(run_wait(basement.inspect_lever('A', scene.log))).to_be_null()
    expect(run_wait(basement.pull_once('A', scene.log))).to_be_null()
    scene.walk_ok = True
    expect(run_wait(basement.inspect_lever('A', scene.log))).to_be_null()
    scene.loc('Lever A', ['Inspect', 'Pull'], effect=lambda op: scene.say('The lever is down.' if op == 'Inspect' else 'You pull lever a down.'))
    expect(run_wait(basement.inspect_lever('A', scene.log))).to_be(True)
    expect(run_wait(basement.pull_once('A', scene.log))).to_be(True)
    expect(escape.next_escape_move('r3', []).kind).to_be('stuck')
    expect(escape.next_escape_move('r3', list(range(64))).kind).to_be('inspect')
    expect(escape.flip_lever([0], 'A')).to_equal([escape.BIT['A']])
    for room in escape.ROOMS:
        for state in [0, 7, 15, 31, 63]:
            move = escape.next_escape_move(room, [state])
            expect(move.kind in ['door', 'pull', 'climb', 'stuck']).to_be(True)
    region = spy_on(basement, 'basement_region', returns='r3')
    planner = spy_on(basement, 'next_escape_move', returns=Record({'kind': 'stuck', 'reason': 'no route'}))
    expect(run_wait(basement.escape_to_entry(scene.log))).to_be(False)
    planner.mock_return_value(Record({'kind': 'inspect', 'lever': 'A'}))
    spy_on(basement, 'inspect_lever', impl=answer(True))
    expect(run_wait(basement.escape_to_entry(scene.log))).to_be(False)
    planner.mock_return_value(Record({'kind': 'pull', 'lever': 'A'}))
    spy_on(basement, 'pull_once', impl=answer(False))
    expect(run_wait(basement.escape_to_entry(scene.log))).to_be(False)
    region.mock_return_value('entry')
    expect(run_wait(basement.escape_to_entry(scene.log))).to_be(True)


test('basement recovery learns lever state without assuming that a silent pull changed it', basement_recovery)


def shilo_find_room():
    from rs2004.quests.defs.shilo import finds, ahzarhoon
    scene = Scene()
    find = finds.AH_ZA_RHOON_FINDS.TATTERED
    for i in range(28):
        scene.item(100, 'Junk')
    expect(run_wait(ahzarhoon.room_for_find(find, scene.log))).to_be(False)
    scene.pack = []
    for i in range(27):
        scene.item(100, 'Junk')
    scene.item(379, 'Lobster', actions=['Eat'], effect=lambda op: scene.take(379))
    expect(run_wait(ahzarhoon.room_for_find(find, scene.log))).to_be(True)
    snap = snapshot(free_slots=0, inv={'junk': 28})
    expect(finds.prepare_finds_trip(snap, False).kind).to_be('deposit')
    snap.inv = {}
    expect(finds.room_for_finds(snap, 3)).to_be_null()
    snap.free_slots = 28
    snap.bank_known = False
    expect(finds.prepare_finds_trip(snap, False).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_ids = {find.item.id: 1}
    expect(finds.prepare_finds_trip(snap, False).items[0].get('id')).to_be(find.item.id)
    snap.inv_ids = {entry.id: 1 for entry in [finds.SV_ITEM.TATTERED_SCROLL, finds.SV_ITEM.CRUMPLED_SCROLL, finds.SV_ITEM.BONE_KEY]}
    expect(finds.prepare_finds_trip(snap, False)).to_be_null()


test('Shilo makes room before a find can fall to the floor and retrieves copies which suppress world spawns', shilo_find_room)


def top_up_and_spare_key():
    from rs2004.quests.defs.horror import fight as horror
    from rs2004.quests.defs.scorpcatcher import dungeon
    scene = Scene()
    scene.points = 0
    spy_on(horror.prayer, 'points', impl=lambda: scene.points)
    spy_on(horror.prayer, 'max', returns=70)
    spy_on(horror.prayer, 'full', impl=lambda: scene.points >= 70)
    spy_on(horror, 'casting_gear_ready', returns=True)
    scene.stats['hitpoints'] = 50
    spy_on(horror.skills, 'level', returns=85)
    scene.item(139, 'Prayer potion(3)', actions=['Drink'], effect=lambda op: setattr(scene, 'points', 70))
    scene.item(379, 'Lobster', actions=['Eat'], effect=lambda op: scene.stats.update({'hitpoints': 85}))
    run_wait(horror.top_up(scene.log))
    expect(scene.points).to_be(70)
    expect(scene.stats['hitpoints']).to_be(85)
    expect(run_wait(horror.ready_to_summon())).to_be(True)
    scene.points = 0
    scene.pack[0]._fields['interact'] = lambda op: False
    run_wait(horror.top_up(scene.log))
    expect(scene.points).to_be(0)
    scene.pack = []
    for i in range(28):
        scene.item(100, 'Junk')
    expect(run_wait(dungeon.make_key_room(scene.log))).to_be(False)


test('Horror tops up prayer and hitpoints before a spawn while Scorpion Catcher refuses a full untrimmable pack', top_up_and_spare_key)


def known_state_shortcuts():
    import rs2004.quests.defs.vampireslayer as vampire
    import rs2004.quests.defs.demonslayer as demon
    from rs2004.quests.defs.familycrest import chronozon
    scene = Scene()
    scene.status = 'complete'
    expect(run_wait(vampire.read_vampire_slayer_stage())).to_be(vampire.VAMPIRE_SLAYER_STAGE.COMPLETE)
    scene.status = 'not_started'
    expect(run_wait(vampire.read_vampire_slayer_stage())).to_be(vampire.VAMPIRE_SLAYER_STAGE.NOT_STARTED)
    scene.status = 'unknown'
    expect(run_wait(vampire.read_vampire_slayer_stage())).to_be_null()
    scene.item(526, 'Bones', demon.BONES_NEEDED)
    expect(run_wait(demon.grind_goblins(scene.log))).to_be(True)
    expect(demon.decide(snapshot(combat_level=1)).kind).to_be('wait')
    expect(chronozon.magic_penalty('Unknown armour')).to_be(0)
    spy_on(chronozon, 'in_chronozon_lair', returns=True)
    spy_on(chronozon, 'chronozon', returns=Record({'id': 1}))
    expect(run_wait(chronozon.walk_to_chronozon(scene.log))).to_be(True)
    scene.item(100, 'Armour')
    worn = spy_on(chronozon.equipment, 'equip_by_id', impl=answer(True))
    run_wait(chronozon.wear_back([100]))
    expect(worn.calls[0]).to_equal((100,))


test('known journals, completed gathering and a visible Chronozon avoid redundant world interactions', known_state_shortcuts)


def recover_map():
    import rs2004.quests.defs.dragonslayer as dragon
    snap = snapshot(bank_ids={dragon.DS_ID.MAZE_KEY: 1})
    oracle = spy_on(dragon, 'in_oracle_chest_room', returns=False)
    maze = spy_on(dragon, 'in_maze', returns=False)
    expect(dragon.gather_map_again(snap).items[0].get('id')).to_be(dragon.DS_ID.MAZE_KEY)
    snap.bank_ids = {}
    expect('Oziach' in dragon.gather_map_again(snap).name).to_be(True)
    snap.inv_ids = {dragon.DS_ID.MAP_MELZAR: 1}
    snap.bank_ids = {dragon.DS_ID.MAP_ORACLE: 1}
    expect(dragon.gather_map_again(snap).kind).to_be('withdraw')
    maze.mock_return_value(True)
    expect(dragon.gather_map_again(snap).name).to_be("walk out of Melzar's Maze")
    oracle.mock_return_value(True)
    snap.inv_ids[dragon.DS_ID.MAP_ORACLE] = 1
    expect(dragon.gather_map_again(snap).name).to_be('leave the oracle chest room')
    oracle.mock_return_value(False)
    maze.mock_return_value(False)
    snap.bank_ids = {}
    spy_on(dragon, 'map_pieces', returns=quest_step('wait', reason='missing map'))
    expect(dragon.gather_map_again(snap).reason).to_be('missing map')
    snap.inv_ids = {}
    snap.bank_known = False
    expect(dragon.hire_ned(snap).kind).to_be('scan_bank')
    snap.bank_known = True
    snap.bank_ids = {dragon.DS_ID.MAP: 1}
    expect(dragon.hire_ned(snap).items[0].get('id')).to_be(dragon.DS_ID.MAP)
    snap.inv_ids = {dragon.DS_ID.MAP: 1}
    expect(dragon.hire_ned(snap).kind).to_be('talk')


test('lost Dragon Slayer maps retrieve banked keys and pieces while escaping rooms before hiring Ned', recover_map)

"""Lighthouse repairs, the six wall slots, both dagannoths and the post-quest exit."""

from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.quests.defs.horror import dungeon, fight, lighthouse
from rs2004.quests.defs.horror.areas import HD_ID, HD_ITEM, HD_LOC, HD_TILE
from rs2004.reach import reach
from rs2004.tabs import prayer


def answer(value):
    def wait(*args, **kwargs):
        return value
        yield
    return wait


def give(scene, id):
    def effect(*args):
        scene.item(id, 'Quest item')
    return effect


def bridge():
    scene = Scene(HD_TILE.BRIDGE_WEST)
    scene.walk_ok = False
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(False)
    scene.walk_ok = True
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(False)
    for at in [HD_TILE.BRIDGE_WEST, HD_TILE.BRIDGE_EAST]:
        scene.loc(HD_LOC.BRIDGE, tile=at)
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(False)
    scene.item(HD_ID.PLANK, HD_ITEM.PLANK, count=2, on_use=lambda target: False)
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(False)
    scene.pack = []
    scene.item(HD_ID.PLANK, HD_ITEM.PLANK, count=2)
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(True)
    expect(scene.logged('took no plank')).to_be(True)
    scene.pack = []

    def used(target):
        scene.pack[0].count -= 1

    scene.item(HD_ID.PLANK, HD_ITEM.PLANK, count=2, on_use=used)
    scene.chat.pages = ['continue']
    expect(run_wait(lighthouse.repair_bridge(scene.log))).to_be(True)
    expect(scene.logged('bridge built')).to_be(True)


test('both bridge halves use their exact tile and confirm consumed planks', bridge)


def lighthouse_climbs():
    scene = Scene(HD_TILE.LIGHTHOUSE_DOOR)
    expect(run_wait(lighthouse.enter_lighthouse(scene.log))).to_be(False)
    scene.loc_op_effect = lambda *args: setattr(scene, 'at', HD_TILE.QUEST_STAIRS_BASE)
    expect(run_wait(lighthouse.enter_lighthouse(scene.log))).to_be(True)
    expect(run_wait(lighthouse.enter_lighthouse(scene.log))).to_be(True)
    scene.loc_op_status = 'unreachable'
    expect(run_wait(lighthouse.climb_to_light(scene.log))).to_be(False)
    scene.loc_op_status = 'done'

    def up(*args):
        scene.at = Tile(scene.at.x, scene.at.z, scene.at.level + 1)

    scene.loc_op_effect = up
    expect(run_wait(lighthouse.climb_to_light(scene.log))).to_be(True)
    scene.at = HD_TILE.REAL_STAIRS_L2
    scene.loc_op_status = 'unreachable'
    expect(run_wait(lighthouse.descend_to_basement(scene.log))).to_be(False)
    scene.loc_op_status = 'done'

    def down(name, op):
        if name == HD_LOC.LADDER:
            scene.at = HD_TILE.BASEMENT_DOWN
        elif scene.at.level == 2:
            scene.at = HD_TILE.QUEST_STAIRS_L1
        else:
            scene.at = HD_TILE.QUEST_STAIRS_BASE

    scene.loc_op_effect = down
    expect(run_wait(lighthouse.descend_to_basement(scene.log))).to_be(True)
    expect(run_wait(lighthouse.descend_to_basement(scene.log))).to_be(True)
    scene.at = None
    expect(lighthouse._level(-1)).to_be(-1)


test('lighthouse climbing crosses the broken and repaired copies then reaches the basement', lighthouse_climbs)


def light_repair():
    scene = Scene(HD_TILE.QUEST_LIGHT)
    scene.walk_ok = False
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(False)
    scene.walk_ok = True
    scene.item(HD_ID.SWAMP_TAR, HD_ITEM.SWAMP_TAR)
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(False)
    scene.loc(HD_LOC.LIGHT)
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(False)
    scene.pack = []
    scene.item(HD_ID.SWAMP_TAR, HD_ITEM.SWAMP_TAR, on_use=lambda target: False)
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(False)
    scene.pack = []
    scene.item(HD_ID.SWAMP_TAR, HD_ITEM.SWAMP_TAR, on_use=lambda target: scene.take(HD_ID.SWAMP_TAR))
    scene.item(HD_ID.MOLTEN_GLASS, HD_ITEM.MOLTEN_GLASS, on_use=lambda target: scene.take(HD_ID.MOLTEN_GLASS))
    scene.item(HD_ID.TINDERBOX, HD_ITEM.TINDERBOX,
               on_use=lambda target: setattr(scene, 'at', HD_TILE.REAL_STAIRS_L2))
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(True)
    expect(lighthouse.in_quest_lighthouse(scene.at)).to_be(False)
    scene.at = HD_TILE.QUEST_LIGHT
    scene.pack = []
    expect(run_wait(lighthouse.repair_light(set(), scene.log))).to_be(False)


test('tar and glass are consumed before lighting teleports into the repaired lighthouse', light_repair)


def wall_slots():
    scene = Scene(HD_TILE.WALL_SOUTH)
    scene.walk_ok = False
    expect(run_wait(dungeon.load_wall(scene.log))).to_be_null()
    scene.walk_ok = True
    expect(run_wait(dungeon.load_wall(scene.log))).to_be_null()
    scene.loc(HD_LOC.WALL, ['Study'])
    expect(len(run_wait(dungeon.load_wall(scene.log)))).to_be(6)
    for slot in dungeon.SLOTS:
        scene.item(slot.id, slot.item)
    expect(run_wait(dungeon.load_wall(scene.log))).to_equal([])
    scene.pack = []
    for slot in dungeon.SLOTS:
        scene.item(slot.id, slot.item, on_use=lambda target: False)
    expect(run_wait(dungeon.load_wall(scene.log))).to_equal([])
    scene.pack = []
    for slot in dungeon.SLOTS:
        scene.item(slot.id, slot.item, on_use=lambda target: scene.say('You place a rune into the slot in the wall'))
    expect(run_wait(dungeon.load_wall(scene.log))).to_equal([])
    expect(scene.logged('placed the')).to_be(True)


test('all six wall slots are attempted and missing ingredients are reported to the door oracle', wall_slots)


def wall_and_ladder():
    scene = Scene(HD_TILE.LIGHTHOUSE_DOOR)
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.at = HD_TILE.WALL_SOUTH
    loaded = spy_on(dungeon, 'load_wall', impl=answer(None))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    loaded.mock_implementation(answer(['Air rune']))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.loc(HD_LOC.WALL, ['Open'], tile=Tile(2517, 4627, 1), effect=lambda op: False)
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.locs = []
    scene.loc(HD_LOC.WALL, ['Open'], tile=Tile(2517, 4627, 1))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.locs = []
    scene.loc(HD_LOC.WALL, ['Open'], tile=Tile(2517, 4627, 1),
              effect=lambda op: scene.say('You cannot see any way to move it'))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    loaded.mock_implementation(answer([]))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.at = HD_TILE.BASEMENT_DOWN
    scene.walk_ok = False
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.walk_ok = True
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.loc(HD_LOC.LADDER, ['Climb'], tile=HD_TILE.BASEMENT_DOWN, effect=lambda op: False)
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.locs = []
    scene.loc(HD_LOC.LADDER, ['Climb'], tile=HD_TILE.BASEMENT_DOWN)
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(False)
    scene.locs = []
    scene.loc(HD_LOC.LADDER, ['Climb'], tile=HD_TILE.BASEMENT_DOWN,
              effect=lambda op: setattr(scene, 'at', Tile(HD_TILE.BASEMENT_DOWN.x, HD_TILE.BASEMENT_DOWN.z, 0)))
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(True)
    expect(run_wait(dungeon.open_wall_and_descend(scene.log))).to_be(True)


test('the strange wall reports empty slots and its far-side ladder must land in the cavern', wall_and_ladder)


def postquest_exit():
    scene = Scene()
    auto = spy_on(game, 'set_auto_retaliate', returns=None)
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(False)
    scene.at = HD_TILE.LIGHTHOUSE_DOOR
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(True)
    scene.at = HD_TILE.POSTQUEST_LADDER
    scene.walk_ok = False
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(False)
    scene.walk_ok = True
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(False)
    scene.loc(HD_LOC.LADDER, ['Climb'], tile=HD_TILE.POSTQUEST_LADDER,
              effect=lambda op: setattr(scene, 'at', HD_TILE.REAL_LIGHTHOUSE_L0))
    scene.loc(HD_LOC.DOORWAY, ['Walk-through'], tile=HD_TILE.REAL_LIGHTHOUSE_L0.translate(0, -1), effect=lambda op: setattr(scene, 'at', HD_TILE.LIGHTHOUSE_DOOR))
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(True)
    expect(auto.calls[-1]).to_equal((True,))

    def broken(log):
        raise ValueError('ladder failed')
        yield

    spy_on(dungeon, '_climb_out', impl=broken)
    scene.at = HD_TILE.POSTQUEST_LADDER
    try:
        run_wait(dungeon.exit_after_quest(scene.log))
        raise AssertionError('expected the climb exception')
    except ValueError:
        expect(auto.calls[-1]).to_equal((True,))


test('the post-quest ladder restores auto-retaliate after success, failure and exceptions', postquest_exit)


def casting_gear_with_real_bonus_table():
    Scene(HD_TILE.JOSSIK)
    staff = Fake(id=1381, name='Staff of air')
    hat = Fake(id=579, name='Wizards hat')
    armour = Fake(id=1113, name='Rune chainbody')
    unknown = Fake(id=99999, name='Unknown accessory')
    gear = spy_on(fight.equipment, 'items', returns=[staff, hat])
    expect(fight.casting_gear_ready()).to_be(True)
    gear.mock_return_value([staff, unknown])
    expect(fight.casting_gear_ready()).to_be(True)
    gear.mock_return_value([staff, armour])
    expect(fight.casting_gear_ready()).to_be(False)
    gear.mock_return_value([hat])
    expect(fight.casting_gear_ready()).to_be(False)
    gear.mock_return_value([])
    expect(fight.casting_gear_ready()).to_be(False)


test('casting readiness uses the real bonus table for staff, robes and penalizing armour', casting_gear_with_real_bonus_table)


def fight_world():
    scene = Scene(HD_TILE.JOSSIK)
    scene.item(379, 'Lobster', 8)
    spy_on(fight.equipment, 'items', returns=[Fake(id=1381, name='Staff of air')])
    spy_on(fight, 'casting_gear_ready', returns=True)
    spy_on(prayer, 'full', returns=True)
    spy_on(game, 'open_side_tab', impl=answer(True))
    spy_on(game, 'set_auto_retaliate', returns=None)
    spy_on(game, 'facing', returns=None)
    spy_on(prayer, 'points', returns=50)
    spy_on(prayer, 'active', returns=True)
    spy_on(prayer, 'set', impl=answer(True))
    return scene


def jossik():
    scene = fight_world()
    scene.walk_ok = False
    expect(run_wait(fight.poke_jossik(scene.log))).to_be(False)
    scene.walk_ok = True
    op = spy_on(reach, 'entity_op', impl=answer('unreachable'))
    expect(run_wait(fight.poke_jossik(scene.log))).to_be(False)
    op.mock_implementation(answer('done'))
    expect(run_wait(fight.poke_jossik(scene.log))).to_be(True)
    scene.stats['magic'] = 1
    expect(run_wait(fight.fight_junior(scene.log))).to_be(False)
    expect(run_wait(fight.fight_mother(scene.log))).to_be(False)
    scene.stats['magic'] = 60
    spy_on(fight, 'melee_ready', returns=True)
    spy_on(fight, 'melee_weapon_name', returns='Sword')

    def inspect(plan, log):
        expect(plan.protect).to_be('melee' if plan.handover else 'missiles')
        if plan.handover:
            expect(plan.element(None)).to_be('Wind blast')
            expect(plan.melee).to_be_null()
        else:
            for id, element in fight.FORM_ELEMENT.items():
                expect(plan.element(Fake(id=id))).to_be(element + ' blast')
            expect(plan.element(Fake(id=fight.RANGED_FORM))).to_be_null()
            expect(plan.element(Fake(id=999))).to_be_null()
            expect(plan.melee(Fake(id=fight.MELEE_FORM))).to_be(True)
        return True
        yield

    spy_on(fight, 'fight_loop', impl=inspect)
    expect(run_wait(fight.fight_junior(scene.log))).to_be(True)
    expect(run_wait(fight.fight_mother(scene.log))).to_be(True)


test('Jossik summons the fights and each mother form selects the correct elemental spell', jossik)


def combat_rounds():
    scene = fight_world()
    scene.won = False
    scene.target = None
    plan = Fake(what='test dagannoth', protect='melee', guard=10, target=lambda: scene.target,
                won=lambda: scene.won, melee=None, element=lambda target: 'Wind blast', summon_delay=6)
    poke = spy_on(fight, 'poke_jossik', impl=answer(False))
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    poke.mock_implementation(answer(True))
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    scene.target = scene.npc('Dagannoth', ['Attack'], id=1347)
    cast = spy_on(game, 'cast_on_npc', returns=False)
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    expect(scene.logged('could not select')).to_be(True)
    cast.mock_return_value(True)
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    plan.melee = lambda target: True
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    scene.target = scene.npc('Dagannoth', ['Attack'], effect=lambda op: False)
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    expect(scene.logged('could not attack')).to_be(True)
    scene.won = True
    plan.handover = 'missiles'
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(True)
    plan.handover = None
    scene.stats['prayer'] = 1
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(False)
    expect(scene.logged('need Prayer')).to_be(True)
    scene.stats['prayer'] = 99
    active = spy_on(prayer, 'active', returns=False)
    protection = fight.Protection('melee')
    run_wait(protection.hold())
    expect(protection.arms).to_be(1)
    expect(protection.active()).to_be('none')


test('dagannoth combat handles absent targets, refused spells, melee forms and prayer handover', combat_rounds)


def fight_supply_interruptions():
    for mode in ['prayer-refused', 'prayer-raised', 'dose-refused', 'eat-refused', 'eat', 'already-meleeing']:
        scene = fight_world()
        target = scene.npc('Dagannoth', ['Attack'], id=1347)
        scene.raised = mode not in ['prayer-refused', 'prayer-raised']
        def hold():
            if mode == 'prayer-raised':
                scene.raised = True
            return True
            yield
        protection = Fake(arms=0, up=lambda: scene.raised, active=lambda: 'melee', hold=hold)
        leaving = spy_on(fight, 'leave_for_supplies', answer(True))
        spy_on(fight, 'should_drink', returns=mode == 'dose-refused')
        spy_on(fight, 'dose_item', returns=Fake(id=143))
        spy_on(fight, 'drink_dose', answer(False))
        spy_on(fight, 'hungry', returns=mode in ['eat', 'eat-refused'])
        spy_on(fight, 'best_food', returns=Fake(interact=lambda op: mode != 'eat-refused'))
        if mode == 'already-meleeing':
            spy_on(game, 'facing', returns=('npc', target.index))
        plan = Fake(what='test', protect='melee', guard=4, target=lambda: target, won=lambda: False,
                    melee=lambda target: True, element=lambda target: None, summon_delay=1)
        state = Fake(handed_over=False, next=None)
        result = run_wait(fight._fight_rounds(plan, protection, state, scene.log))
        escape = mode in ['prayer-refused', 'dose-refused', 'eat-refused']
        expect(result).to_be(escape)
        expect(len(leaving.calls)).to_be(1 if escape else 0)


test('dagannoth rounds retreat on refused upkeep and avoid reclicking an active melee target', fight_supply_interruptions)


def jossik_protection_gate():
    scene = fight_world()
    patch(fight, 'ready_to_summon', answer(False))
    expect(run_wait(fight.poke_jossik(scene.log))).to_be(False)
    patch(fight, 'ready_to_summon', answer(True))
    for raised in [False, True]:
        protection = Fake(_kind='missiles', hold=answer(True), up=lambda: raised)
        op = spy_on(reach, 'entity_op', answer('done'))
        expect(run_wait(fight.poke_jossik(scene.log, protection))).to_be(raised)
        expect(len(op.calls)).to_be(1 if raised else 0)


test('Jossik is never summoned before kit preparation and protection are acknowledged', jossik_protection_gate)


def lighthouse_escape_recovery():
    scene = Scene(Tile(2509, 3640, 2))
    spy_on(dungeon, 'settle_scene', impl=instant_ticks)
    for level in [2, 1]:
        current_level = level
        scene.loc(HD_LOC.STAIRS, actions=['Climb-down'], tile=Tile(2509, 3640, level), effect=lambda op: setattr(scene, 'at', Tile(2509, 3640, scene.at.level - 1)))
    doorway = HD_TILE.REAL_LIGHTHOUSE_L0.translate(0, -1)
    scene.loc(HD_LOC.DOORWAY, actions=['Walk-through'], tile=doorway, effect=lambda op: setattr(scene, 'at', HD_TILE.LIGHTHOUSE_DOOR))
    expect(run_wait(dungeon.exit_after_quest(scene.log))).to_be(True)
    expect(scene.at).to_be(HD_TILE.CAUSEWAY_SOUTH)
    expect(dungeon.in_lighthouse(Tile(2509, 3636, 0))).to_be(True)
    expect(dungeon.in_lighthouse(Tile(2508, 3636, 0))).to_be(False)
    scene.at = None
    expect(run_wait(dungeon.leave_lighthouse(scene.log))).to_be(False)
    scene.at = Tile(2509, 3640, 2)
    scene.locs.clear()
    expect(run_wait(dungeon.leave_lighthouse(scene.log))).to_be(False)
    scene.at = Tile(2509, 3640, 0)
    scene.walk_ok = False
    expect(run_wait(dungeon.leave_lighthouse(scene.log))).to_be(False)
    scene.walk_ok = True
    expect(run_wait(dungeon.leave_lighthouse(scene.log))).to_be(False)


test('a restart upstairs in the lighthouse descends, leaves the doorway and reaches the causeway', lighthouse_escape_recovery)


def shared_upkeep_does_not_replace_the_mother_prayer():
    from rs2004.catalogs.tasks import sustain
    from rs2004.quests.defs.horror import horror
    from rs2004.quests.prayer import prayer_upkeep, set_quest_prayer
    run_upkeep = type(sustain).run
    scene = fight_world()
    spy_on(sustain, 'run', impl=lambda: run_upkeep(sustain))
    scene.fighting = True
    scene.stats['prayer'] = 70
    scene.fed = False
    scene.protection = ''
    changes = []
    spy_on(prayer, 'max', returns=70)
    spy_on(prayer, 'available', returns=True)
    spy_on(prayer, 'active', impl=lambda name: scene.protection == name.lower())
    def set_prayer(name, on):
        scene.protection = name.lower() if on else ''
        changes.append(scene.protection)
        return True
        yield
    spy_on(prayer, 'set', impl=set_prayer)
    def upkeep():
        yield from prayer_upkeep()
        scene.fed = True
    stub(sustain, hook=upkeep, running=False)
    set_quest_prayer(horror.pray, scene.log)
    protection = fight.Protection('missiles')
    try:
        run_wait(protection.hold())
        run_wait(sustain.run())
        expect(scene.fed).to_be(True)
        expect(protection.active()).to_be('missiles')
        expect(changes).to_equal(['protect from missiles'])
    except Exception:
        set_quest_prayer(None, None)
        raise
    set_quest_prayer(None, None)


test('the mother keeps missile protection when its food hook runs shared quest upkeep', shared_upkeep_does_not_replace_the_mother_prayer)


def missing_food_does_not_stop_casting():
    scene = fight_world()
    scene.won = False
    scene.pack.clear()
    leaving = spy_on(fight, 'leave_for_supplies', impl=answer(True))
    scene.stats['prayer'] = 70
    target = scene.npc('Dagannoth mother', ['Attack'], id=1352)
    spy_on(fight, 'hungry', returns=True)
    def cast(spell, npc):
        scene.won = True
        return True
    cast_spy = spy_on(game, 'cast_on_npc', impl=cast)
    plan = Fake(what='mother', protect='missiles', guard=8, target=lambda: target,
                won=lambda: scene.won, melee=None, element=lambda npc: 'Water blast',
                summon_delay=8, handover=None)
    expect(run_wait(fight.fight_loop(plan, scene.log))).to_be(True)
    expect(len(cast_spy.calls)).to_be(0)
    expect(len(leaving.calls)).to_be(1)


test('an empty food pack leaves the cavern before continuing the mother fight', missing_food_does_not_stop_casting)

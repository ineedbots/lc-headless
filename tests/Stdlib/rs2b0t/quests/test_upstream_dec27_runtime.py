"""Bounded quest recovery and inventory acknowledgements from December's upstream fixes."""

from rs2004 import execution
from rs2004.execution import event_signal
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.items import inventory
from rs2004.quests.engine import rest
from rs2004.quests.exec import chop, food_room, primitives
from rs2004.quests.defs.ikov import dungeon
from rs2004.quests.defs.princeali import jailbreak
from rs2004.quests.defs.princeali.areas import PA_TILE
from rs2004.quests.defs.princeali.journal import PRINCE_STAGE
from rs2004.quests.defs.regicide import isafdar
from rs2004.quests.defs.legends import jungle
from rs2004.quests.defs.legends.areas import LQ_TILE, LQ_LOC
from rs2004.quests.defs import touristtrap as tt


after_each(lambda: event_signal.set_interrupt(None))


def axe_and_ent():
    scene = Scene(Tile(3200, 3200))
    for name in ['Broken axe', 'Rune pickaxe', 'Rune battleaxe']:
        scene.item(1, name)
    expect(chop.axe_held()).to_be(False)
    expect(chop.chop_stopped(scene.log)).to_be(True)
    scene.wear('Iron axe')
    expect(chop.axe_held()).to_be(True)
    tree = scene.loc('Tree', ['Chop down'])
    expect(chop.tree_stands(tree)).to_be(True)
    scene.npc('Tree', id=444)
    expect(chop.tree_stands(tree)).to_be(False)
    expect(run_wait(chop.chop_tree(tree, lambda: False, 30000))).to_be(False)
    expect(scene.clock).to_be_less_than(30000)
    scene.npcs = []
    scene.later(lambda: scene.item(1511, 'Logs'))
    expect(run_wait(chop.chop_tree(tree, lambda: scene.has(1511), 30000))).to_be(True)
    event_signal.set_interrupt(lambda: True)
    expect(chop.chop_stopped(scene.log)).to_be(True)
    tree._fields['interact'] = lambda op: False
    expect(run_wait(chop.chop_tree(tree, lambda: False, 30000))).to_be(False)


test('quest chopping accepts only working axes and yields promptly to Ents', axe_and_ent)


def fill(scene, n=28):
    for index in range(n):
        item = scene.item(10000 + index, 'Clutter')
        item._fields['slot'] = index


def food_slots():
    scene = Scene()
    fill(scene, 27)
    def last_bite(op):
        scene.take(1895)
    def second_bite(op):
        scene.take(1893)
        scene.item(1895, 'Slice of cake', effect=last_bite)
    def eat(op):
        scene.take(1891)
        scene.item(1893, '2/3 cake', effect=second_bite)
    scene.item(1891, 'Cake', effect=eat)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(True)
    expect(inventory.free()).to_be(1)
    expect(scene.has(1891)).to_be(False)

    scene = Scene()
    fill(scene)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(False)
    expect(scene.logged('no food')).to_be(True)
    scene.take(10000)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(True)


test('finish a cake to free its slot and fail promptly when no food can make room', food_slots)


def food_dish_and_refusals():
    scene = Scene()
    fill(scene, 27)
    def drop(op):
        scene.take(2313)
    def eat(op):
        scene.take(2323)
        scene.item(2313, 'Pie dish', effect=drop)
    scene.item(2323, 'Apple pie', effect=eat)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(True)
    expect(scene.has(2313)).to_be(False)
    scene = Scene()
    fill(scene, 27)
    scene.item(379, 'Lobster', effect=lambda op: False)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(False)
    scene.pack[-1]._fields['interact'] = lambda op: True
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(False)
    event_signal.set_interrupt(lambda: True)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(False)


test('an eaten pie frees room only after its dish drops, and rejected eats stop', food_dish_and_refusals)


def bridge_weight():
    scene = Scene(dungeon.IKOV_TILE.BRIDGE_EAST)
    scene.wear(dungeon.IKOV_NAME.BOOTS)
    spy_on(game, 'weight', impl=lambda: 0 if scene.has(379) else -1)
    scene.item(379, 'Lobster', effect=lambda op: scene.take(379))
    run_wait(dungeon.eat_for_the_bridge(scene.log))
    expect(scene.has(379)).to_be(False)
    expect(game.weight()).to_be(-1)
    spy_on(game, 'weight', returns=0)
    run_wait(dungeon.eat_for_the_bridge(scene.log))
    expect(run_wait(dungeon.cross_bridge(True, scene.log))).to_be(False)
    expect(scene.logged('bridge gives way')).to_be(True)


test('Ikov consumes excess bridge weight and refuses a still nonnegative pack', bridge_weight)


def absent_npc():
    scene = Scene(PA_TILE.KELI)
    stop = primitives.NpcStop('Lady Keli', PA_TILE.KELI, 8, [], away_ms=90000)
    scene.later(lambda: scene.npc('Lady Keli', ['Talk-to']))
    expect(run_wait(primitives.goto_npc(stop, [], scene.log))).to_be(True)
    scene.npcs = []
    expect(run_wait(primitives.goto_npc(stop, [], scene.log))).to_be(False)
    expect(scene.clock).to_be_greater_than_or_equal(90000)
    expect(run_wait(jailbreak.tie_keli(scene.log, PRINCE_STAGE.GUARD_DRUNK))).to_be(False)
    expect(run_wait(jailbreak.tie_keli(scene.log, PRINCE_STAGE.TIED_KELI))).to_be(True)


test('wait for another player to release Keli without treating their rope as ours', absent_npc)


def scout_reentry():
    scene = Scene(Tile(2300, 3200))
    calls = []
    def enter(stage, log):
        calls.append('enter')
        return True
        yield
    def leave(log):
        calls.append('leave')
        return True
        yield
    patch(isafdar, 'enter_voyage_temple', enter)
    patch(isafdar, 'leave_voyage_temple', leave)
    expect(run_wait(isafdar.meet_scouts(scene.log))).to_be(True)
    expect(calls).to_equal(['enter', 'leave'])
    expect(scene.clock).to_be_greater_than_or_equal(45000)
    patch(isafdar, 'enter_voyage_temple', lambda stage, log: failed())
    expect(run_wait(isafdar.meet_scouts(scene.log))).to_be(False)


def failed():
    return False
    yield


test('a silent scout ambush re-enters the cave once and propagates entry failure', scout_reentry)


def jungle_sideways():
    scene = Scene(Tile(LQ_TILE.JUNGLE_MOUTH.x - 2, 2938))
    plant = scene.loc(LQ_LOC.JUNGLE_BUSH, ['Chop-down'], tile=scene.at.translate(1, 0))
    expect(jungle.pick_plant(1)).to_be(plant)
    before = scene.at
    scene.at = before.translate(2, 0)
    expect(jungle.moved_off(before)).to_be(True)
    expect(jungle.plant_stands(plant.tile())).to_be(True)
    scene.locs = []
    expect(jungle.plant_stands(plant.tile())).to_be(False)
    expect(run_wait(jungle.walk_to_crossing(1, scene.log))).to_be(True)
    scene.at = Tile(3200, 3200)
    expect(run_wait(jungle.walk_to_crossing(1, scene.log))).to_be(False)
    scene.at = Tile(LQ_TILE.JUNGLE_MOUTH.x, 2938)
    expect(jungle.side_plant(scene.at)).to_be_null()
    stump = scene.loc('Tree stump', tile=scene.at.translate(0, 1))
    expect(jungle.felled_ahead(1)).to_be(True)
    scene.locs = []
    expect(jungle.felled_ahead(1)).to_be(False)


test('off-column Kharazi tiles chop sideways or walk back to the crossing', jungle_sideways)


def planned_rest():
    scene = Scene()
    spy_on(rest.time, 'time', impl=lambda: scene.clock / 1000)
    rest.take_rest()
    expect(run_wait(rest.rest_until(lambda: False, 300000))).to_be(False)
    expect(rest.take_rest()).to_be(300000)
    expect(rest.take_rest()).to_be(0)
    expect(run_wait(rest.rest_until(lambda: True, 300000))).to_be(True)
    rest.take_rest()


test('intentional recovery rest is measured once and consumed once', planned_rest)


def dart_supplies():
    from rs2004.quests.engine.types import QuestSnapshot
    snap = QuestSnapshot(inv={'coins': 10000}, bank={}, bank_known=True, free_slots=28)
    expect(tt.forge_stock(snap, tt.ITEM.BAR, 1, 4)).to_be(4)
    expect(tt.forge_stock(snap, tt.ITEM.FEATHER, 10, 60)).to_be(60)
    snap.free_slots = 1
    expect(tt.forge_stock(snap, tt.ITEM.BAR, 1, 4)).to_be(1)
    snap.inv = {}
    expect(tt.forge_stock(snap, tt.ITEM.FEATHER, 10, 60)).to_be(10)


test('prototype spares respect food room and purse without losing the minimum attempt', dart_supplies)


def prototype_retries():
    scene = Scene(Tile(3170, 3048))
    scene.loc('Anvil', tile=tt.EXPERIMENTAL_ANVIL, id=tt.LOC.ANVIL)
    calls = []
    def forge(target):
        calls.append('bar')
        scene.pack[0]._fields['count'] -= 1
        if len(calls) < 3:
            scene.chat.pages = ['continue']
            scene.say('You waste the bronze bar.')
        else:
            scene.item(11230, tt.ITEM.DART_TIP)
    scene.item(2349, tt.ITEM.BAR, count=4, on_use=forge)
    expect(run_wait(tt.forge_prototype_tip(scene.log))).to_be(True)
    expect(len(calls)).to_be(3)

    scene = Scene(Tile(3170, 3048))
    scene.item(11230, tt.ITEM.DART_TIP)
    uses = []
    def attach(target):
        uses.append('feather')
        scene.pack[1]._fields['count'] -= 10
        if len(uses) == 3:
            scene.item(11231, tt.ITEM.DART)
    scene.item(314, tt.ITEM.FEATHER, count=60, on_use=attach)
    expect(run_wait(tt.fletch_prototype_dart(scene.log))).to_be(True)
    expect(len(uses)).to_be(3)


test('prototype forging and feathering retry consumed materials without leaving the tent', prototype_retries)


def teleport_first():
    from rs2004.quests.defs import lostcity
    from rs2004.traversal import traversal
    scene = Scene(Tile(2850, 9750))
    calls = []
    def cast(name, log):
        calls.append(name)
        return name == 'Varrock'
        yield
    spy_on(traversal, 'teleports_enabled', returns=True)
    patch(lostcity, 'cast_teleport', cast)
    expect(run_wait(lostcity.leave_dungeon(scene.log))).to_be(True)
    expect(calls).to_equal(['Lumbridge', 'Varrock'])
    expect(scene.walks).to_have_length(0)
    spy_on(traversal, 'teleports_enabled', returns=False)
    expect(run_wait(lostcity.teleport_out(scene.log))).to_be(False)


test('Lost City tries enabled teleports before the Wilderness door', teleport_first)


def card_retries():
    from rs2004.quests.barcrawl import run_barcrawl as crawl
    from rs2004.quests.barcrawl.barcrawl_logic import BARS, BARCRAWL_CARD
    from rs2004.reach import reach
    scene = Scene(BARS[0].tile)
    scene.npc('Bartender', id=BARS[0].id)
    paid = [False]
    tries = []
    def offer(target):
        tries.append(target.id)
        paid[0] = len(tries) >= 3
    scene.item(1, BARCRAWL_CARD, on_use=offer)
    def operate(find, op, expect, **kwargs):
        expect_open = kwargs.get('open_when_unreachable')
        assert expect_open
        taker = find()
        assert taker.tile() == scene.at
        taker.actions()
        taker.interact(op)
        return 'done' if expect() else 'retry'
        yield
    spy_on(reach, 'entity_op', impl=operate)
    expect(run_wait(crawl.hand_card(BARS[0], lambda: paid[0], scene.log))).to_be(True)
    expect(len(tries)).to_be(3)
    paid[0] = False
    scene.pack[0]._fields['use_on'] = lambda target: False
    expect(run_wait(crawl.hand_card(BARS[0], lambda: paid[0], scene.log))).to_be(False)


test('barcrawl holds the card out again after reach failure and stops after four tries', card_retries)


def rest_exception():
    scene = Scene()
    spy_on(rest.time, 'time', impl=lambda: scene.clock / 1000)
    rest.take_rest()
    def broken(cond, ms):
        scene.clock += 2000
        raise ValueError('interrupted rest')
        yield
    spy_on(execution, 'delay_until', impl=broken)
    raised = False
    try:
        run_wait(rest.rest_until(lambda: False, 30000))
    except ValueError:
        raised = True
    expect(raised).to_be(True)
    expect(rest.take_rest()).to_be(2000)


test('a failed intentional rest accounts only the elapsed time and rethrows', rest_exception)


def food_slot_bound():
    scene = Scene()
    spy_on(inventory, 'free', returns=0)
    bites = [0]
    def eat(op):
        bites[0] += 1
        current = scene.pack[0].id
        scene.take(current)
        scene.item(333 if current == 379 else 379, 'Trout' if current == 379 else 'Lobster', effect=eat)
    scene.item(379, 'Lobster', effect=eat)
    expect(run_wait(food_room.eat_for_slots(1, scene.log))).to_be(False)
    expect(bites[0]).to_be(84)


test('food room recovery is bounded when acknowledged replacements never free a slot', food_slot_bound)


def voyage_cave():
    import rs2004.quests.defs.regicide.pass_ as voyage
    from rs2004.quests.defs.regicide import pockets
    scene = Scene(voyage.RG_TILE.ISAFDAR_ENTRY)
    def walked(dest, radius, stage, log):
        return True
        yield
    walk = spy_on(pockets, 'travel_tirannwn', impl=walked)
    expect(run_wait(voyage.enter_voyage_temple(1, scene.log))).to_be(False)
    scene.loc('Cave', ['Enter'], id=voyage.RG_LOC.TEMPLE_ENTRANCE, effect=lambda op: False)
    expect(run_wait(voyage.enter_voyage_temple(1, scene.log))).to_be(False)
    scene.locs = []
    scene.loc('Cave', ['Enter'], id=voyage.RG_LOC.TEMPLE_ENTRANCE)
    patch(voyage, 'regicide_area', lambda tile: 'voyage')
    expect(run_wait(voyage.enter_voyage_temple(1, scene.log))).to_be(True)
    walk.mock_implementation(lambda *args: failed())
    expect(run_wait(voyage.enter_voyage_temple(1, scene.log))).to_be(False)


test('scout re-entry finds and enters the real cave facade and propagates refusal', voyage_cave)


def contested_jungle():
    scene = Scene(Tile(LQ_TILE.JUNGLE_MOUTH.x, 2938))
    chops = [0]
    plants = []
    def regrow():
        scene.locs = list(plants)
    def cut(op):
        chops[0] += 1
        if chops[0] == 1:
            scene.locs = []
            scene.later(lambda: None)
            scene.later(lambda: None)
            scene.later(regrow)
        else:
            scene.at = scene.at.translate(0, 2)
    plants.append(scene.loc(LQ_LOC.JUNGLE_BUSH, ['Chop-down'], tile=scene.at.translate(0, 1), effect=cut))
    expect(run_wait(jungle.chop_through_band(1, lambda: scene.at.z >= 2940, scene.log))).to_be(True)
    expect(chops[0]).to_be(2)
    expect(scene.clock).to_be_less_than(jungle.CHOP_MS)
    scene = Scene(Tile(LQ_TILE.JUNGLE_MOUTH.x, 2938))
    scene.walk_ok = False
    expect(run_wait(jungle.walk_to_crossing(1, scene.log))).to_be(False)
    scene.loc('Tree stump', tile=scene.at.translate(0, 1))
    event_signal.set_interrupt(lambda: True)
    expect(run_wait(jungle.chop_through_band(1, lambda: False, scene.log))).to_be(False)


test('a competing jungle chop regrows and retries without spending the crossing attempt', contested_jungle)


def card_payment_and_interrupt():
    from rs2004.quests.barcrawl import run_barcrawl as crawl
    from rs2004.quests.barcrawl.barcrawl_logic import BARS, BARCRAWL_CARD
    from rs2004.reach import reach
    scene = Scene(BARS[0].tile)
    scene.npc('Bartender', id=BARS[0].id)
    scene.item(1, BARCRAWL_CARD)
    scene.item(995, 'Coins', count=100)
    dispatch = spy_on(reach, 'entity_op', impl=lambda *args, **kwargs: failed())
    drained = spy_on(crawl, 'drive_dialog', impl=lambda *args: failed())
    event_signal.set_interrupt(lambda: True)
    expect(run_wait(crawl.hand_card(BARS[0], lambda: True, scene.log))).to_be(True)
    expect(drained.calls).to_have_length(1)
    expect(dispatch.calls).to_have_length(0)
    event_signal.set_interrupt(None)
    patch(crawl, 'hand_card', lambda *args: answered())
    patch(crawl, 'drive_until', lambda *args: failed())
    read = spy_on(crawl, 'read_card', impl=lambda *args: failed())
    expect(run_wait(crawl.drink_at(BARS[0], scene.log))).to_be(False)
    expect(scene.logged('sold no drink')).to_be(True)
    expect(read.calls).to_have_length(0)


def answered():
    return True
    yield


test('barcrawl yields to interruption and never polls signatures before payment', card_payment_and_interrupt)

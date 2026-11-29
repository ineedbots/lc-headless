"""P8 real action sequences: pyres, chests, noted buyback and potion doses."""

import _core
from rs2004.catalogs.record import Record
from rs2004.execution import event_signal
from rs2004.mortton.minigame import Minigame
from rs2004.mortton.route import MorttonRoute, CHEST_ROOMS
from bots.shades_of_mortton.shop import MorttonShop, withdraw_noted
from bots.shades_of_mortton.supply import Supplies
import bots.shades_of_mortton.shop as buyback


def done(value=True):
    return value
    yield


def world():
    s = Scene(Tile(3504, 3275, 0))
    spy_on(event_signal, 'pending').mock_return_value(False)
    return s


def pyre_sequence():
    s = world()
    stage = s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4093)
    def logs(target):
        assert target.id == 4093
        s.take(3448)
        stage._fields['id'] = 4099
    def bones(target):
        assert target.id == 4099
        s.take(3404)
        stage._fields['id'] = 4105
    s.item(3448, 'Magic pyre logs', on_use=logs)
    s.item(3404, 'Fiyr remains', on_use=bones)
    s.item(590, 'Tinderbox')
    def light(op):
        assert op == 'Light'
        s.stats['firemaking'] = 1000
        s.on_ground(3465, 'Silver key', tile=Tile(3503, 3275, 0))
        return True
    stage._fields['interact'] = light
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.cremate(4)
    assert outcome and m.stats.burned == 1
    assert s.has(3465) and not s.has(3448) and not s.has(3404)
    assert not m.pending()


def interrupted_stack():
    s = world()
    pending = [False]
    spy_on(event_signal, 'pending').mock_implementation(lambda: pending[0])
    stage = s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4093)
    def stack(target):
        s.take(3448)
        stage._fields['id'] = 4099
        pending[0] = True
    s.item(3448, 'Magic pyre logs', on_use=stack)
    def lay(target):
        s.take(3404)
        stage._fields['id'] = 4105
    s.item(3404, 'Fiyr remains', on_use=lay)
    s.item(590, 'Tinderbox')
    def light(op):
        s.stats['firemaking'] = 1000
        s.on_ground(995, 'Coins', tile=Tile(3503, 3275, 0))
        return True
    stage._fields['interact'] = light
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.cremate(4)
    assert not outcome and m.pending() and s.has(3404)
    pending[0] = False
    outcome = yield from m.resume()
    assert outcome and not m.pending() and m.stats.burned == 1


def chest_sequence():
    s = world()
    s.item(3465, 'Silver key red', 2)
    spy_on(MorttonRoute, 'area').mock_implementation(lambda *args: done())
    spy_on(MorttonRoute, 'local').mock_implementation(lambda *args: done())
    def open_chest(op):
        s.take(3465)
        s.item(3465, 'Silver key red', 1)
        s.item(1941, 'Swamp paste', 10)
    s.loc('Silver chest', ['Open'], tile=CHEST_ROOMS[3465].tile, id=4126, effect=open_chest)
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.open_chests(3)
    assert outcome and m.stats.chests == 1 and inventory.count_by_id(3465) == 1
    outcome = yield from m.open_chests(3)
    assert not outcome and m.stats.chests == 1


def buyback_sequence():
    s = world()
    s.item(380, 'Lobster note', 5)
    s.item(995, 'Coins', 10000)
    store = []
    spy_on(buyback, 'note_id').mock_return_value(380)
    spy_on(buyback, 'purchase_budget').mock_return_value(100)
    spy_on(MorttonShop, 'open').mock_implementation(lambda: done())
    spy_on(shop, 'side_com').mock_return_value(3823)
    row = Record({'id': 380, 'slot': 0, 'com': 3823, '_ops': ['Sell 1', 'Sell 5']})
    spy_on(reader, 'inventory').mock_return_value([row])
    spy_on(shop, 'stock').mock_implementation(lambda: store)
    def click(item, op):
        assert op == 2
        if item.id == 380:
            s.take(380)
            pending_stock = store
            s.later(lambda: pending_stock.append(Record({'id': 379, 'count': 5, 'slot': 0, 'com': 3900, '_ops': ['Buy 1', 'Buy 5']})))
        else:
            s.item(379, 'Lobster', 5)
            store.clear()
        return True
    spy_on(_core, 'inv_button').mock_implementation(click)
    shop_port = MorttonShop(Supplies(s.log), lambda: done())
    outcome = yield from shop_port.refill(379, 5)
    assert outcome and not shop_port.pending()
    assert inventory.count_by_id(379) == 5 and not s.has(380)


def note_cleanup():
    s = world()
    spy_on(buyback, 'note_id').mock_return_value(380)
    spy_on(bank, 'count_by_id').mock_return_value(5)
    modes = []
    spy_on(bank, 'set_note_mode').mock_implementation(lambda value: done(modes.append(value) or True))
    spy_on(bank, 'withdraw_x_by_id').mock_implementation(lambda *args: done(False))
    outcome = yield from withdraw_noted(379, 5)
    assert not outcome and modes == [True, False]


test('magic pyre consumes logs and Fiyr remains, verifies XP and collects pillar reward', pyre_sequence)
test('interrupted stacked pyre resumes without consuming another log', interrupted_stack)
test('silver chest opens exactly once and preserves the access key', chest_sequence)
test('native noted buyback waits for stock arriving after its backpack sale receipt', buyback_sequence)
test('failed noted withdrawal restores unnoted bank mode', note_cleanup)

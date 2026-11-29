"""P8 lost acknowledgements, full packs and bounded navigation waits."""

from rs2004.catalogs.record import Record
from rs2004.execution import event_signal
from rs2004.game import direct_navigator
from rs2004.mortton.minigame import Minigame
from rs2004.mortton.route import MorttonRoute, CHEST_ROOMS, T


def done(value=True):
    return value
    yield


def world(at=None):
    s = Scene(at or Tile(3504, 3275))
    spy_on(event_signal, 'pending').mock_return_value(False)
    return s


def chest_pending_and_capacity():
    s = world()
    m = Minigame(s.log, lambda: done())
    m._chest = Record({'id': 3465, 'before': 2, 'paste': 0, 'started': 0})
    s.item(3465, 'Silver key', 1)
    s.item(1941, 'Swamp paste', 10)
    outcome = yield from m.open_chests(3)
    assert outcome and not m.pending() and m.stats.chests == 1
    m._chest = Record({'id': 3465, 'before': 1, 'paste': 10, 'started': 0})
    outcome = yield from m.open_chests(3)
    assert not outcome and m.stats.chests == 1
    s.item(3465, 'Silver key', 1)
    for i in range(24):
        s.item(379, 'Lobster')
    outcome = yield from m.open_chests(3)
    assert not outcome and inventory.count_by_id(3465) == 2


def chest_refused_or_unacknowledged():
    s = world()
    s.item(3465, 'Silver key', 2)
    spy_on(MorttonRoute, 'area').mock_implementation(lambda *args: done())
    spy_on(MorttonRoute, 'local').mock_implementation(lambda *args: done())
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.open_chests(3)
    assert not outcome and not m.pending()
    chest = s.loc('Silver chest', ['Open'], id=4126, tile=CHEST_ROOMS[3465].tile, effect=lambda op: False)
    outcome = yield from m.open_chests(3)
    assert not outcome and not m.pending()
    chest._fields['interact'] = lambda op: True
    outcome = yield from m.open_chests(3)
    assert not outcome and m.stats.chests == 0 and inventory.count_by_id(3465) == 2


def pyre_travel_and_acknowledgements():
    s = world(T(7, 34))
    m = Minigame(s.log, lambda: done())
    spy_on(MorttonRoute, 'exit').mock_implementation(lambda: done(False))
    outcome = yield from m.cremate(4)
    assert not outcome and not m.pending()
    s.at = Tile(3504, 3275)
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from m.cremate(4)
    assert not outcome
    spy_on(event_signal, 'pending').mock_return_value(False)
    s.item(590, 'Tinderbox')
    s.item(3448, 'Magic pyre logs')
    s.item(3404, 'Fiyr remains')
    s.walk_ok = False
    outcome = yield from m.cremate(4)
    assert not outcome and s.has(3448)
    s.walk_ok = True
    s.loc('Funeral Pyre', ['Light'], id=4093, tile=s.at)
    outcome = yield from m.cremate(4)
    assert not outcome and m.pending() and s.has(3448)
    s.locs.clear()
    s.on_ground(995, 'Coins', tile=Tile(3503, 3275))
    outcome = yield from m.resume()
    assert outcome and not m.pending() and m.stats.burned == 1


def navigation_limits():
    s = world()
    spy_on(direct_navigator, 'walk').mock_return_value(True)
    r = MorttonRoute(s.log, lambda: done())
    outcome = yield from r.local(Tile(3509, 3275))
    assert not outcome and s.ticks >= 90
    r = MorttonRoute(s.log, lambda: done(False))
    outcome = yield from r.local(s.at)
    assert not outcome
    outcome = yield from r.local(s.at, combat=False)
    assert outcome
    s.item(3465, 'Silver key')
    r = MorttonRoute(s.log, lambda: done())
    s.walk_ok = False
    outcome = yield from r.area(0)
    assert not outcome
    s.walk_ok = True
    outcome = yield from r.area(0)
    assert not outcome
    s.loc('Door', ['Open'], id=4132, effect=lambda op: True)
    outcome = yield from r.area(0)
    assert not outcome


test('pending chest receipts settle before capacity prevents further openings', chest_pending_and_capacity)
test('missing, refused and unacknowledged chests never consume or credit keys', chest_refused_or_unacknowledged)
test('failed pyre travel and missing stack acknowledgement preserve pending ownership', pyre_travel_and_acknowledgements)
test('navigation is bounded when clicks, arrival and entrance acknowledgement are absent', navigation_limits)

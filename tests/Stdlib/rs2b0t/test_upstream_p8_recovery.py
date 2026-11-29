"""Failed/interrupted funeral ownership and combat recovery outcomes."""

from rs2004.catalogs.record import Record
from rs2004.execution import event_signal
from rs2004.navigation import reachability
from rs2004.mortton.minigame import Minigame
from rs2004.mortton.route import MorttonRoute, T


def done(value=True):
    return value
    yield


def world(at=None):
    s = Scene(at or Tile(3504, 3275))
    spy_on(event_signal, 'pending').mock_return_value(False)
    return s


def funeral(burning=False, expires=49):
    return Record({'tile': Tile(3504, 3275), 'pillar': Tile(3503, 3275), 'expires': expires,
                   'remains': 3404, 'burning': burning, 'lighting_xp': None, 'reward_until': 50})


def absent_and_expired():
    s = world()
    m = Minigame(s.log, lambda: done())
    outcome = yield from m._collect_reward()
    assert not outcome
    outcome = yield from m._finish_chest()
    assert not outcome
    outcome = yield from m.resume()
    assert outcome
    outcome = yield from m.cremate(4)
    assert not outcome
    s.item(590, 'Tinderbox')
    outcome = yield from m.cremate(4)
    assert not outcome
    m._funeral = funeral(expires=0)
    m._funeral.reward_until = 0
    outcome = yield from m.resume()
    assert not outcome and not m.pending() and m.stats.burned == 0
    m._funeral = funeral(burning=True)
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from m._collect_reward()
    assert not outcome and m.pending()
    outcome = yield from m.resume()
    assert not outcome and m.pending()


def pyre_refusals():
    s = world()
    s.item(590, 'Tinderbox')
    s.item(3448, 'Magic pyre logs', on_use=lambda target: False)
    s.item(3404, 'Fiyr remains')
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.cremate(4)
    assert not outcome and not m.pending()
    s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4093)
    outcome = yield from m.cremate(4)
    assert not outcome and not m.pending() and s.has(3448)
    m._funeral = funeral()
    s.locs.clear()
    s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4099)
    s.take(3404)
    outcome = yield from m.resume()
    assert not outcome and m.pending()
    s.item(3404, 'Fiyr remains', on_use=lambda target: False)
    outcome = yield from m.resume()
    assert not outcome and m.pending()
    s.locs.clear()
    s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4105, effect=lambda op: False)
    outcome = yield from m.resume()
    assert not outcome and m._funeral.lighting_xp is None


def lighting_ack_and_dialogue():
    s = world()
    m = Minigame(s.log, lambda: done())
    m._funeral = funeral()
    m._funeral.lighting_xp = 1
    s.stats['firemaking'] = 100
    s.chat.pages = ['continue']
    s.on_ground(995, 'Coins', tile=Tile(3503, 3275))
    outcome = yield from m.resume()
    assert outcome and m.stats.burned == 1
    m._funeral = funeral(burning=True)
    s.chat.pages = ['continue']
    spy_on(chat_dialog, 'continue_').mock_implementation(lambda: done(False))
    outcome = yield from m._collect_reward()
    assert not outcome and m.pending()


def no_reward_no_credit():
    s = world()
    s.item(590, 'Tinderbox')
    m = Minigame(s.log, lambda: done())
    m._funeral = funeral()
    s.loc('Funeral Pyre', ['Light'], tile=s.at, id=4105)
    outcome = yield from m.resume()
    assert not outcome and m.stats.burned == 0 and m.pending()
    s.locs.clear()
    m._funeral.lighting_xp = None
    outcome = yield from m.resume()
    assert not outcome and m.pending()
    m._funeral = funeral(burning=True)
    m._funeral.reward_until = 1
    outcome = yield from m.resume()
    assert not outcome and not m.pending() and m.stats.burned == 0


def chest_failures():
    s = world()
    s.item(3465, 'Silver key', 2)
    m = Minigame(s.log, lambda: done(False))
    outcome = yield from m.open_chests(3)
    assert not outcome
    m = Minigame(s.log, lambda: done())
    spy_on(MorttonRoute, 'area').mock_implementation(lambda *args: done(False))
    outcome = yield from m.open_chests(3)
    assert not outcome and inventory.count_by_id(3465) == 2
    m._chest = Record({'id': 3465, 'before': 2, 'paste': 0, 'started': 0})
    s.chat.pages = ['continue']
    spy_on(chat_dialog, 'continue_').mock_implementation(lambda: done(False))
    outcome = yield from m.resume()
    assert not outcome and m.pending()
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from m._finish_chest()
    assert not outcome and m.pending()


def hunt_refusals():
    s = world()
    spy_on(reachability, 'can_reach').mock_return_value(True)
    spy_on(npcs, 'all').mock_implementation(lambda: s.npcs)
    m = Minigame(s.log, lambda: done())
    s.npc('Loar Shade', ['Attack'], id=1241, effect=lambda op: False)
    outcome = yield from m.hunt(0, 1)
    assert not outcome and m.stats.kills == 0
    s.npcs.clear()
    s.walk_ok = False
    outcome = yield from m.hunt(0, 1)
    assert not outcome
    s.walk_ok = True
    outcome = yield from m.hunt(0, 1)
    assert not outcome and s.ticks >= 24
    s.on_ground(3396, 'Loar remains', effect=lambda op: False)
    outcome = yield from m._take(3396)
    assert not outcome
    s.at = T(7, 34)
    spy_on(MorttonRoute, 'area').mock_implementation(lambda *args: done(False))
    outcome = yield from m.hunt(4, 1)
    assert not outcome
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from m._safe()
    assert not outcome
    spy_on(event_signal, 'pending').mock_return_value(False)
    s.at = Tile(3490, 3290)
    s.npc('Loar Shade', ['Attack'], id=1241)
    for i in range(28):
        s.item(379, 'Lobster')
    outcome = yield from m.hunt(0, 1)
    assert not outcome and m.stats.kills == 0


def missing_kill_ack():
    s = world()
    spy_on(reachability, 'can_reach').mock_return_value(True)
    s.npc('Loar Shade', ['Attack'], id=1241)
    spy_on(npcs, 'all').mock_return_value([])
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.hunt(0, 1)
    assert not outcome and m.stats.kills == 0
    calls = [0]
    def upkeep():
        calls[0] += 1
        return done(calls[0] < 4)
    m = Minigame(s.log, upkeep)
    outcome = yield from m.hunt(0, 1)
    assert not outcome and m.stats.kills == 0


test('missing supplies and expired unclaimed funerals never increment rewards', absent_and_expired)
test('refused log, remains and lighting actions retain acknowledged ownership', pyre_refusals)
test('delayed lighting XP and reward dialogue resume the owned funeral', lighting_ack_and_dialogue)
test('missing lighting XP and expired rewards never credit a cremation', no_reward_no_credit)
test('chest travel and dialogue failures preserve keys and pending receipts', chest_failures)
test('unreachable camps and refused attacks or ground takes fail without credit', hunt_refusals)
test('vanished shades without remains and unsafe drop waits never credit kills', missing_kill_ack)

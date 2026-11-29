"""P8 walking and combat over the real generator controllers."""

from rs2004.execution import event_signal
from rs2004.game import direct_navigator
from rs2004.navigation import reachability
from rs2004.mortton.route import MorttonRoute, CATACOMB_DOORS, T
from rs2004.mortton.minigame import Minigame


def done(value=True):
    return value
    yield


def world(at=None):
    s = Scene(at or Tile(3490, 3290, 0))
    spy_on(event_signal, 'pending').mock_return_value(False)
    spy_on(game, 'scene_ready').mock_return_value(True)
    return s


def hunting():
    s = world()
    spy_on(reachability, 'can_reach').mock_return_value(True)
    spy_on(npcs, 'all').mock_implementation(lambda: s.npcs)
    def attack(op):
        assert op == 'Attack'
        s.npcs.clear()
        s.on_ground(3396, 'Loar remains')
    s.npc('Loar Shade', ['Attack'], id=1241, effect=attack)
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.hunt(0, 1)
    assert outcome and m.stats.kills == 1 and s.has(3396)
    outcome = yield from m.hunt(0, 0)
    assert not outcome
    outcome = yield from m.hunt(9, 1)
    assert not outcome


def hunt_camps_and_retreat():
    s = world(T(7, 34))
    spy_on(reachability, 'can_reach').mock_return_value(True)
    spy_on(MorttonRoute, 'area').mock_implementation(lambda *args: done())
    spy_on(MorttonRoute, 'local').mock_implementation(lambda *args: done())
    s.on_ground(3404, 'Fiyr remains')
    m = Minigame(s.log, lambda: done())
    outcome = yield from m.hunt(4, 1)
    assert outcome and m.stats.kills == 1
    s.ground.clear()
    outcome = yield from m.hunt(4, 1)
    assert not outcome and s.ticks >= 24
    unsafe = Minigame(s.log, lambda: done(False))
    spy_on(MorttonRoute, 'exit').mock_implementation(lambda: done())
    outcome = yield from unsafe.hunt(4, 1)
    assert not outcome and s.logged('retreat')


def local_failures():
    s = world()
    r = MorttonRoute(s.log, lambda: done())
    def walk(tile):
        s.at = tile
        return True
    spy_on(direct_navigator, 'walk').mock_implementation(walk)
    outcome = yield from r.local(Tile(3492, 3290))
    assert outcome and s.at.x == 3492
    outcome = yield from r.local(Tile(3492, 3290, 1))
    assert not outcome
    spy_on(direct_navigator, 'walk').mock_return_value(False)
    outcome = yield from r.local(Tile(3498, 3290))
    assert not outcome
    outcome = yield from r.area(0)
    assert not outcome
    outcome = yield from r.area(-1)
    assert outcome
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from r.local(s.at)
    assert not outcome


def dungeon_route():
    s = world()
    s.item(3466, 'Silver key brown')
    area = [15]
    def walk(tile):
        s.at = tile
        return True
    spy_on(direct_navigator, 'walk').mock_implementation(walk)
    def reachable(tile, max_steps=None):
        return any([(door.from_ == area[0] and tile.equals(door.at)) or
                    (door.to == area[0] and tile.equals(door.across)) for door in CATACOMB_DOORS])
    spy_on(reachability, 'can_reach').mock_implementation(reachable)
    def entrance(op):
        s.at = T(38, 58)
        area[0] = 15
    s.loc('Door', ['Open'], id=4132, effect=entrance)
    def add_door(door):
        scene = s
        current = area
        def opened(op):
            if scene.at.equals(door.at):
                scene.at = door.across
                current[0] = door.to
            else:
                assert scene.at.equals(door.across)
                scene.at = door.at
                current[0] = door.from_
        scene.loc('Door', ['Open'], id=door.id, tile=door.at, effect=opened)
    for door in CATACOMB_DOORS:
        add_door(door)
    r = MorttonRoute(s.log, lambda: done())
    outcome = yield from r.area(0)
    assert outcome and area[0] == 0
    s.take(3466)
    outcome = yield from r.area(15)
    assert outcome and area[0] == 15
    def leave(op):
        s.at = Tile(3485, 3322)
    s.loc('Door', ['Open'], id=4106, tile=T(37, 62), effect=leave)
    outcome = yield from r.exit()
    assert outcome and s.at.z == 3322


test('hunt attacks an eligible shade and collects its remains', hunting)
test('higher-tier camp recovery and unsafe combat request retreat', hunt_camps_and_retreat)
test('local walking acknowledges arrival, wrong floors, refused clicks and interruptions', local_failures)
test('real catacomb controller enters, crosses keyed doors and retreats without spending access key', dungeon_route)

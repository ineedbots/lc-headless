"""Scoped local-walk checks from rs2b0t's adapter/sceneWalkGuard.ts (MIT)."""

import _core
from rs2004.geometry import Tile

_guards = []


class SceneWalkGuard:
    """Run a walk under predicate(here, path, interaction); close on host shutdown."""

    def __init__(self, predicate):
        self.predicate = predicate

    def __enter__(self):
        _guards.append(self)
        return self

    def __exit__(self, *args):
        self.close()

    def close(self):
        if self in _guards:
            _guards.remove(self)

    def run(self, walk):
        """Drive a walk and release its guard after success or an exception."""
        self.__enter__()
        try:
            result = yield from walk
        except Exception:
            self.close()
            raise
        self.close()
        return result


def allowed(dest, interaction=False, points=None):
    if not _guards:
        return True
    here = Tile(_core.get_x(), _core.get_z(), _core.get_level())
    dest = Tile.from_tile(dest)
    if dest.level != here.level:
        return False
    if points is None:
        points = _core.find_path(dest.x, dest.z)
    if points is None:
        return False
    path = [here]
    for x, z in points:
        step = path[-1]
        if max(abs(x - step.x), abs(z - step.z)) > 104:
            return False
        while step.x != x or step.z != z:
            dx, dz = x - step.x, z - step.z
            step = step.translate(1 if dx > 0 else (-1 if dx < 0 else 0), 1 if dz > 0 else (-1 if dz < 0 else 0))
            path.append(step)
    return all([guard.predicate(here, path, interaction) for guard in list(_guards)])


def walk_to(x, z, run=False, core=None):
    source = core if core is not None else _core
    if _guards and not allowed(Tile(x, z, source.get_level())):
        return False
    return source.walk_to(x, z, run)


def interaction_allowed(target, points=None):
    return not _guards or allowed(target.tile(), interaction=True, points=points)


def path_allowed(points):
    if not _guards or not points:
        return True
    if not isinstance(points, (list, tuple)) or any([not isinstance(point, (list, tuple)) or len(point) != 2 for point in points]):
        raise TypeError('walk_path needs (x, z) pairs')
    return allowed(Tile(points[-1][0], points[-1][1], _core.get_level()), points=points)

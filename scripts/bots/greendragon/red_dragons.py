"""Red Dragon Isle positioning from rs2b0t 8210032 (MIT)."""

from rs2004.geometry import Tile
from rs2004.hunting.logic import body_origin, gap_to
from rs2004.navigation import reachability


def approach_tile(here, dragon):
    origin = body_origin(dragon.network_tile(), dragon.size)
    return Tile(max(origin.x - 1, min(here.x, origin.x + dragon.size)),
                max(origin.z - 1, min(here.z, origin.z + dragon.size)), here.level)


def safe_red_walk(here, end, scene, target=None):
    if here.level != end.level:
        return False
    threats = set([dragon.index for dragon in scene if dragon.targets_me()])
    if target:
        threats.add(target.index)
    step = Tile.from_tile(here)
    while True:
        for dragon in scene:
            if gap_to(step, dragon.network_tile(), dragon.size) <= 4:
                threats.add(dragon.index)
        if len(threats) > 1:
            return False
        if step.equals(end):
            return True
        dx, dz = end.x - step.x, end.z - step.z
        step = step.translate(1 if dx > 0 else (-1 if dx < 0 else 0), 1 if dz > 0 else (-1 if dz < 0 else 0))


def red_target(here, candidates, scene):
    attacker = ([dragon for dragon in scene if dragon.targets_me()] or [None])[0]
    if attacker:
        return ([dragon for dragon in candidates if dragon.index == attacker.index] or [None])[0]
    for dragon in sorted(candidates, key=lambda candidate: gap_to(here, candidate.network_tile(), candidate.size)):
        crowded = any([other.index != dragon.index and gap_to(approach_tile(other.network_tile(), dragon), other.network_tile(), other.size) <= 4 for other in scene])
        if not crowded and safe_red_walk(here, approach_tile(here, dragon), scene, dragon):
            return dragon
    return None


def red_retreat_tile(here, dragons):
    if not dragons:
        return None
    def clearance(tile):
        return min([gap_to(tile, dragon.network_tile(), dragon.size) for dragon in dragons])
    start = Tile.from_tile(here)
    best = clearance(start)
    destination = None
    for dx in [-1, 0, 1]:
        for dz in [-1, 0, 1]:
            if not dx and not dz:
                continue
            step = start
            for index in range(8):
                next_tile = step.translate(dx, dz)
                if not reachability.can_step(step, next_tile) or clearance(next_tile) < clearance(step):
                    break
                step = next_tile
                score = clearance(step)
                if score > best:
                    best, destination = score, step
    return destination

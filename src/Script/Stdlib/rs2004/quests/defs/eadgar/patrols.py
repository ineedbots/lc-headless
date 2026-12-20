"""Storeroom patrol windows from rs2b0t's quests/defs/eadgar/patrols.ts (MIT, see thirdparty/rs2b0t)."""

import math
from rs2004.catalogs.record import Record
from rs2004.geometry import Tile


def path(points):
    x, z = points[0]
    origin = Tile(44 * 64, 157 * 64, 0)
    tiles = [origin.translate(x, z)]
    for end_x, end_z in points[1:]:
        while x != end_x or z != end_z:
            x += (1 if end_x > x else -1) if end_x != x else 0
            z += (1 if end_z > z else -1) if end_z != z else 0
            tiles.append(origin.translate(x, z))
    return tiles


def circuit(corners):
    return path(corners + [corners[0]])[:-1]


patrols = {
    1142: circuit([(34, 44), (43, 44), (43, 41), (34, 41)]),
    1144: circuit([(39, 41), (39, 38), (43, 38), (43, 41)]),
    1146: circuit([(45, 32), (47, 32), (44, 29), (45, 29), (48, 32), (48, 37), (45, 37)]),
    1148: circuit([(42, 28), (42, 34), (39, 34), (39, 28)]),
    1149: circuit([(48, 37), (48, 32), (45, 29), (44, 29), (47, 32), (45, 32), (45, 37)]),
}
storeroom_legs = [
    Record({'guards': [1142, 1144, 1149], 'tiles': path([(45, 44), (43, 44), (43, 38), (46, 38)])}),
    Record({'guards': [1146, 1149], 'tiles': path([(46, 38), (45, 37), (45, 34), (43, 34), (43, 35)])}),
    Record({'guards': [1148], 'tiles': path([(43, 35), (43, 34), (42, 34), (42, 28), (41, 28), (40, 27)])}),
]


def sees(route, phase, player):
    here = route[phase % len(route)]
    following = route[(phase + 1) % len(route)]
    last = route[(phase - 1) % len(route)]
    dx, dz = following.x - here.x, following.z - here.z
    return any([tile.equals(player) for tile in [here, here.translate(dx, dz), here.translate(2 * dx, 2 * dz),
                                                here.translate(here.x - last.x, here.z - last.z)]])


def safe_run(guards, tiles, previous, current):
    for id in guards:
        route = patrols.get(id)
        before, now = previous.get(id), current.get(id)
        if not route or before is None or now is None:
            return False
        matched = False
        for phase in range(len(route)):
            if not route[phase].equals(now) or not route[(phase - 1) % len(route)].equals(before):
                continue
            matched = True
            for run_tick in range(1, math.ceil((len(tiles) - 1) / 2) + 1):
                landing = tiles[min(run_tick * 2, len(tiles) - 1)]
                for tick in range(run_tick - 1, run_tick + 2):
                    if sees(route, phase + tick, landing):
                        return False
        if not matched:
            return False
    return True

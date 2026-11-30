"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/route.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.geometry import Tile
from rs2004.game import game, skills, direct_navigator
from rs2004.items import inventory
from rs2004.entities import locs, npcs, ground_items
from rs2004.dialogue import chat_dialog
from rs2004.traversal import traversal
from rs2004.navigation import reachability
from rs2004.execution import event_signal
from rs2004.reach import find_scene_target

from rs2004.catalogs.record import Record

__all__ = ['CATACOMB_DOORS', 'catacomb_path', 'CAMPS', 'CAMP_AREAS', 'PYRE_TILE', 'CHEST_ROOMS', 'in_catacombs', 'inventory_counts', 'MorttonRoute']

from rs2004.mortton.data import ID, KEY_CHESTS, key_tier


def T(x, z):
    return Tile(3456 + x, 9664 + z, 0)


rows = [
    [4109, 5, 29, 0, 0, 1],
    [4109, 5, 38, 0, 0, 2],
    [4109, 5, 47, 0, 0, 3],
    [4109, 5, 56, 0, 0, 4],
    [4108, 9, 3, 0, 5, 6],
    [4108, 9, 10, 0, 5, 7],
    [4108, 9, 17, 0, 5, 8],
    [4108, 9, 23, 0, 5, 9],
    [4109, 11, 32, 0, 10, 0],
    [4107, 15, 46, 1, 10, 11],
    [4108, 16, 3, 2, 5, 12],
    [4108, 16, 10, 2, 5, 13],
    [4108, 16, 17, 2, 5, 14],
    [4106, 23, 59, 0, 15, 16],
    [4107, 30, 46, 1, 10, 17],
    [4108, 33, 3, 0, 5, 18],
    [4108, 33, 10, 0, 5, 19],
    [4108, 33, 17, 0, 5, 20],
    [4107, 37, 48, 3, 15, 10],
    [4107, 42, 46, 1, 10, 22],
    [4107, 48, 46, 1, 10, 23],
    [4106, 48, 59, 2, 15, 24],
    [4108, 55, 32, 2, 10, 5],
    [4107, 55, 46, 1, 10, 25],
    [4107, 61, 46, 1, 10, 26],
]


CATACOMB_DOORS = []
for id, x, z, angle, origin, target in rows:
    dx, dz = [[-1, 0], [0, 1], [1, 0], [0, -1]][angle]
    CATACOMB_DOORS.append(Record({'id': id, 'at': T(x, z), 'across': T(x + dx, z + dz),
                                 'from_': origin, 'to': target, 'tier': id - 4106}))


def catacomb_path(from_, to, counts):
    tier = max([-1] + [key_tier(id) for id, count in counts.items() if count > 0])
    seen = set([from_])
    queue = [Record({'area': from_, 'path': []})]
    i = 0
    while i < len(queue):
        node = queue[i]
        i += 1
        if node.area == to:
            return node.path
        for door in CATACOMB_DOORS:
            entering = door.from_ == node.area
            if not entering and door.to != node.area:
                continue
            if entering and tier < door.tier:
                continue
            next_ = (door.to if entering else door.from_)
            if (next_ in seen):
                continue
            seen.add(next_)
            queue.append(Record({
                'area': next_,
                'path': list(node.path) + [Record({
                'door': door,
                'stand': (door.at if entering else door.across),
                'land': (door.across if entering else door.at),
                'from_': node.area,
                'to': next_,
            })],
            }))
    return None


CAMPS = [Tile(3490, 3290), T(38, 58), T(32, 40), T(49, 21), T(7, 34)]
CAMP_AREAS = [-1, 15, 10, 5, 0]
PYRE_TILE = Tile(3504, 3275)
chest_rows = [
    [16, 19, 62],
    [16, 18, 57],
    [16, 15, 62],
    [16, 14, 57],
    [16, 12, 59],
    [11, 15, 49],
    [11, 20, 50],
    [11, 15, 52],
    [11, 20, 53],
    [11, 17, 54],
    [6, 7, 1],
    [6, 5, 1],
    [6, 3, 4],
    [6, 2, 1],
    [6, 1, 2],
    [1, 2, 30],
    [1, 2, 28],
    [2, 2, 40],
    [3, 1, 49],
    [4, 3, 55],
]
CHEST_ROOMS = {}
for i, row in enumerate(chest_rows):
    area, x, z = row
    CHEST_ROOMS[3450 + i] = Record({'area': area, 'tile': T(x, z)})


def in_catacombs():
    t = game.tile()
    return not not t and t.level == 0 and t.x >= 3456 and t.x < 3520 and t.z >= 9664 and t.z < 9728


def inventory_counts():
    return {_k: _v for _k, _v in [[key.id, inventory.count_by_id(key.id)] for key in KEY_CHESTS]}


class MorttonRoute:
    def __init__(self, log, upkeep):
        self._log = log
        self._upkeep = upkeep

    def _ready(self, combat):
        if event_signal.pending():
            return False
        ready = yield from self._upkeep()
        if ready or not combat:
            return True
        yield from self.exit()
        return False

    def local(self, tile, radius=0, combat=True):
        for tick in range(90):
            _w10 = yield from self._ready(combat)
            if not (_w10):
                return False
            me = game.tile()
            if not me or me.level != tile.level:
                return False
            if max(abs(me.x - tile.x), abs(me.z - tile.z)) <= radius:
                return True
            if tick % 3 == 0 and not (direct_navigator.walk(tile)):
                return False
            yield from execution.delay_ticks(1)
        return False

    def area(self, target, combat=True):
        if not in_catacombs():
            if target < 0:
                return True
            if not any([count > 0 for _1, count in list(inventory_counts().items())]):
                return False
            _w12 = yield from traversal.walk_resilient(Tile(3485, 3322), radius=1, attempts=2, timeout_ms=180000, log=self._log)
            if not (_w12):
                return False
            entrance = locs.query().where(lambda loc: loc.id == ID.ENTRANCE_LEFT or loc.id == ID.ENTRANCE_RIGHT).nearest()
            if not entrance or not (entrance.interact('Open')):
                return False
            _w13 = yield from execution.delay_until(in_catacombs, 8000)
            if not (_w13):
                return False
            yield from execution.delay_until(game.scene_ready, 8000)
        for crossings in range(12):
            _w14 = yield from self._ready(combat)
            if not (_w14):
                return False
            me = game.tile()
            if not me:
                return False
            _flat15 = []
            for door in CATACOMB_DOORS:
                _flat15.extend([Record({'area': door.from_, 'tile': door.at}), Record({'area': door.to, 'tile': door.across})])
            reachable = sorted([node for node in _flat15 if reachability.can_reach(node.tile, max_steps=4096)], key=lambda a: a.tile.distance_to(Tile.from_tile(me)))
            current = reachable[0].area if reachable else None
            if current is None:
                return False
            if current == target:
                return True
            _v16 = catacomb_path(current, target, inventory_counts())
            step = _v16[0] if _v16 else None
            _c17 = not step
            if not _c17:
                _w18 = yield from self.local(step.stand, 0, combat)
                _c17 = not (_w18)
            if _c17:
                return False
            def find_door():
                expected = step.door
                return locs.query().where(lambda loc: loc.id == expected.id and loc.tile().equals(expected.at)).nearest()
            door = yield from find_scene_target(find_door, 4)
            if not door or event_signal.pending() or not (door.interact('Open')):
                return False

            def _fn19():
                tile = game.tile()
                return not not tile and tile.x == step.land.x and tile.z == step.land.z
            _w20 = yield from execution.delay_until(_fn19, 7000)
            if not (_w20):
                return False
        return False

    def exit(self):
        if not in_catacombs():
            return True
        _w22 = yield from self.area(15, False)
        _c21 = not (_w22)
        if not _c21:
            _w23 = yield from self.local(T(37, 61), 0, False)
            _c21 = not (_w23)
        if _c21:
            return False
        door = locs.query().where(lambda loc: loc.id == 4106 and loc.tile().equals(T(37, 62))).nearest()
        _c24 = not not door and not not (door.interact('Open'))
        if not (_c24):
            return _c24
        _result25 = yield from execution.delay_until(lambda: not in_catacombs(), 8000)
        return _result25

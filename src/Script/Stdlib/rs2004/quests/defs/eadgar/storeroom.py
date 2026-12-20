"""Ported from rs2b0t's src/bot/api/ai/quests/defs/eadgar/storeroom.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.reach import find_scene_target
from rs2004 import execution
from rs2004.catalogs.record import Record
import math
from rs2004.entities import locs, npcs
from rs2004.game import game, direct_navigator
from rs2004.execution import event_signal
from rs2004.quests.defs.eadgar.patrols import safe_run, storeroom_legs
from rs2004.items import inventory
from rs2004.quests.defs.eadgar.areas import ER_ITEM, ER_LOC, ER_TILE
from rs2004.quests.exec.prompts import prompt_loc, settle_scene
from rs2004.traversal import traversal

__all__ = ['take_storeroom_key', 'unlock_storeroom', 'take_goutweed', 'retrieve_parrot']


def held_id(id):
    return inventory.count_by_id(id)


def take_storeroom_key(log):
    """Open the kitchen drawers, then search the fake bottom for the Storeroom key."""
    if held_id(ER_ITEM.STOREROOM_KEY.id) > 0:
        return True
    _w1 = yield from traversal.walk_resilient(ER_TILE.KITCHEN_DRAWERS, radius=2, attempts=3, timeout_ms=240000, log=log)
    if not (_w1):
        return False
    shut = yield from find_scene_target(lambda: locs.query().where(lambda loc: loc.id == ER_LOC.KITCHEN_DRAWERS).action('Open').within(6).nearest())
    if shut:
        if not (shut.interact('Open')):
            return False
        yield from execution.delay_until(lambda: locs.query().where(lambda loc: loc.id == ER_LOC.KITCHEN_DRAWERS_OPEN).within(6).nearest() is not None, 8000)
    _result2 = yield from prompt_loc(Record({
        'name': 'Kitchen Drawers',
        'op': 'Search',
        'near': ER_TILE.KITCHEN_DRAWERS,
        'id': ER_LOC.KITCHEN_DRAWERS_OPEN,
        'within': 6,
        'expect': lambda: held_id(ER_ITEM.STOREROOM_KEY.id) > 0,
    }), log)
    return _result2


# Why: the door reads the key out of the pack, so a spent key is the only client-visible proof the unlock landed; the stage varp is not transmitted.
def unlock_storeroom(log):
    """Unlock the Storeroom Door from the corridor south of it."""
    if held_id(ER_ITEM.STOREROOM_KEY.id) == 0:
        log('no Storeroom key in the pack')
        return False
    _w3 = yield from traversal.walk_resilient(ER_TILE.STOREROOM_DOOR_OUT, radius=1, attempts=3, timeout_ms=240000, log=log)
    if not (_w3):
        return False
    yield from settle_scene()
    _result4 = yield from prompt_loc(Record({
        'name': 'Storeroom Door',
        'op': 'Open',
        'near': ER_TILE.STOREROOM_DOOR_OUT,
        'id': ER_LOC.STOREROOM_DOOR,
        'within': 4,
        'expect': lambda: held_id(ER_ITEM.STOREROOM_KEY.id) == 0,
    }), log)
    return _result4


def guard_tiles(ids):
    return {npc.id: npc.network_tile() for npc in npcs.all() if npc.id in ids}


def take_goutweed(log):
    """Cross one leg in a verified patrol window, then search from beside the crate."""
    if held_id(ER_ITEM.GOUTWEED.id) > 0:
        return True
    here = game.tile()
    if here is None:
        return False
    if storeroom_legs[2].tiles[-1].equals(here):
        crate = locs.query().where(lambda loc: loc.id == ER_LOC.GOUTWEED_CRATE and ER_TILE.GOUTWEED_CRATE.equals(loc.tile())).action('Search').nearest()
        if not crate or not crate.interact('Search'):
            return False
        found = yield from execution.delay_until_ticks(lambda: held_id(ER_ITEM.GOUTWEED.id) > 0, 8)
        return found
    for leg in storeroom_legs:
        offsets = [index for index, tile in enumerate(leg.tiles) if tile.equals(here)]
        if not offsets or offsets[0] == len(leg.tiles) - 1:
            continue
        remaining = leg.tiles[offsets[0]:]
        target = remaining[-1]
        ticks = math.ceil((len(remaining) - 1) / 2)
        log(f'waiting for a patrol window to {target}')
        ready = yield from execution.delay_until_ticks(lambda: game.energy() >= 2 * ticks or event_signal.pending(), 180)
        if not ready or event_signal.pending():
            return False
        if not game.run_enabled():
            if not game.set_run(True):
                return False
            enabled = yield from execution.delay_until_ticks(lambda: game.run_enabled(), 5)
            if not enabled:
                return False
        previous = guard_tiles(leg.guards)
        for wait in range(120):
            yield from execution.delay_ticks(1)
            at = game.tile()
            if at is None or not remaining[0].equals(at) or event_signal.pending() or not game.run_enabled():
                return False
            current = guard_tiles(leg.guards)
            if safe_run(leg.guards, remaining, previous, current):
                log(f'running to {target}')
                if not direct_navigator.walk(target, run=True):
                    return False
                arrived = yield from execution.delay_until_ticks(lambda: game.tile() is not None and target.equals(game.tile()), ticks + 4)
                return arrived
            previous = current
        log('no safe crossing observed during the patrol watch')
        return False
    reached = yield from traversal.walk_resilient(storeroom_legs[0].tiles[0], radius=0, attempts=3, timeout_ms=240000, log=log)
    return reached


def retrieve_parrot(log):
    """Take the parrot back out from under the torture rack."""
    return prompt_loc(Record({
        'name': 'Rack',
        'op': 'Search',
        'near': ER_TILE.RACK,
        'id': ER_LOC.RACK,
        'within': 6,
        'expect': lambda: held_id(ER_ITEM.DRUNK_PARROT.id) > 0,
    }), log)

"""Shield and spider-zone checks from rs2b0t 8210032 fieldRoute (MIT)."""

from rs2004.catalogs.dragon_shield import dragon_shield_worn

SPIDER_ZONES = [{'min_x': 3134, 'max_x': 3194, 'min_z': 3719, 'max_z': 3755, 'level': 0},
                {'min_x': 3257, 'max_x': 3334, 'min_z': 3771, 'max_z': 3845, 'level': 0}]
RED_ROUTE = {'deny_transport_names': ['Spirit Tree']}


def clearance(tile, zone):
    return max(zone['min_x'] - tile.x, tile.x - zone['max_x'], zone['min_z'] - tile.z, tile.z - zone['max_z'])


def safe_field_click(here, path, interaction):
    if not dragon_shield_worn():
        return False
    for zone in SPIDER_ZONES:
        if zone['level'] != here.level:
            continue
        gap = clearance(here, zone)
        if interaction:
            if len(path) - 1 >= gap:
                return False
            continue
        for tile in path:
            next_gap = clearance(tile, zone)
            if next_gap <= 0 and (gap > 0 or next_gap < gap):
                return False
            gap = next_gap
    return True


def walk_to_red_field(anchor, log, guard):
    arrived = yield from guard.run(_walk_to_red_field(anchor, log))
    return arrived


def _walk_to_red_field(anchor, log):
    for attempt in range(3):
        if event_signal.pending() or not dragon_shield_worn():
            return False
        walked = yield from traversal.walk_to(anchor, radius=4, timeout_ms=300000, max_expansions=1200000,
                                             policy=RED_ROUTE, avoid_zones=SPIDER_ZONES, log=log)
        here = game.tile()
        if walked and here is not None and here.level == anchor.level and here.distance_to(anchor) <= 4:
            return True
        if event_signal.pending():
            return False
        log('No safe route to Red Dragon Isle. Waiting to retry.')
        yield from execution.delay_ticks(5)
    return False

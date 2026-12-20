"""Persistent site avoidance after two other players stay for ten seconds."""

from bots.account_leveler.record import Record
from rs2004.geometry import Tile

CROWD_PREFIX = 'crowd:'
CROWD_COOLDOWN = 30 * 60000


def crowd_key(tile):
    return CROWD_PREFIX + str(tile.x) + ',' + str(tile.z) + ',' + str(tile.level or 0)


def near(a, b, radius):
    return a is not None and b is not None and (a.level or 0) == (b.level or 0) and max(abs(a.x - b.x), abs(a.z - b.z)) <= radius


def spot_crowded(tile, memory, now):
    for key, until in memory.cooldowns.items():
        if until <= now or not key.startswith(CROWD_PREFIX):
            continue
        parts = key[len(CROWD_PREFIX):].split(',')
        if len(parts) != 3:
            continue
        try:
            other = Tile(int(parts[0]), int(parts[1]), int(parts[2]))
        except ValueError:
            continue
        if near(tile, other, 8):
            return True
    return False


def training_area(plan):
    from rs2004.catalogs import MINING_LOCATIONS, WOODCUTTING_LOCATIONS, FIRE_SPOTS, cook_location
    if not plan.script:
        return None
    if plan.script == 'Fisher' or plan.script == 'GreenDragon' or plan.quest:
        return None
    spot = None
    bank_tile = None
    radius = 10
    if plan.script == 'ArdyThiever':
        from rs2004.catalogs.thieving import target_spot
        target = target_spot(plan.settings.get('thieve_target'))
        spot, radius = target.anchor, target.leash
    elif plan.script == 'JiveDragons':
        if plan.settings.get('site') == 'wilderness-red':
            return None
        spot = Tile(3096, 3814, 0) if plan.settings.get('site') == 'wilderness-green' else Tile(2890, 9797, 0)
        radius = 16
    elif plan.script in ['Miner', 'Woodcutter']:
        rows = MINING_LOCATIONS if plan.script == 'Miner' else WOODCUTTING_LOCATIONS
        for row in rows:
            if row.name == plan.settings.get('location'):
                spot = row.spot
                bank_tile = row.bank_stand
                radius = row.camp_radius or 16
                break
    elif plan.script == 'CookBot':
        site = cook_location(plan.settings.get('location'))
        if site and site.surface:
            spot, bank_tile, radius = site.surface.stand, site.bank.tile, 4
    elif plan.script == 'Firemaker':
        plot = FIRE_SPOTS.get(plan.settings.get('location'))
        if plot:
            spot = Tile((plot.x0 + plot.x1) // 2, (plot.z0 + plot.z1) // 2, 0)
            bank_tile = Tile.from_tile(plot.bank)
            radius = (plot.x1 - plot.x0) // 2 + 1
    elif plan.script in ['AutoFighter', 'Thiever', 'RangingGuild']:
        spot = plan.settings.get('coordinates') or plan.travel
        radius = plan.settings.get('leash_radius', 10)
    elif plan.script == 'SmelterBot':
        spot, radius = plan.settings.get('furnace_stand'), 4
    elif plan.script in ['RuneCrafter', 'JiveRC', 'EssMiner']:
        temples = {'Air runes': 44, 'Water runes': 42, 'Earth runes': 41, 'Fire runes': 40, 'Cosmic runes': 33, 'Nature runes': 37, 'Law runes': 38}
        map_x = 45 if plan.script == 'EssMiner' else temples.get(plan.settings.get('rune'))
        if map_x is not None:
            spot, radius = Tile(map_x * 64 + 32, 75 * 64 + 32, 0), 31
    else:
        fixed = {'TannerBot': Tile(3277, 3191, 0), 'JiveDragons': Tile(2890, 9797, 0),
                 'FlaxAIO': Tile(2741, 3444, 0), 'EdgevilleMonkeyBars': Tile(3121, 9964, 0),
                 'GnomeCourse': Tile(2474, 3436, 0), 'SmithingBot': Tile(3188, 3425, 0)}
        spot = fixed.get(plan.script)
        radius = 20 if plan.script == 'GnomeCourse' else 10
    return Record({'spot': Tile.from_tile(spot), 'bank': Tile.from_tile(bank_tile) if bank_tile else None, 'radius': radius}) if spot else None


def crowd_blocked(plan, memory, now):
    area = training_area(plan)
    return area is not None and spot_crowded(area.spot, memory, now)


def gathering_firemaking_yews(plan):
    return plan.script == 'Woodcutter' and plan.objective == 'firemaking' and plan.settings.get('tree_name') == 'Yew'


def on_training_site(area, tile):
    return near(area.spot, tile, area.radius) and not (area.bank and near(area.bank, tile, 3))


class CrowdWatch:
    def __init__(self):
        self.seen = {}
        self.site = ''
        self.last = 0

    def reset(self):
        self.seen = {}

    def observe(self, now, area, here, self_name, others):
        site = crowd_key(area.spot)
        if site != self.site or now - self.last > 2500:
            self.reset()
        self.site, self.last = site, now
        present = {}
        if on_training_site(area, here):
            for player in others:
                name = (player.name or '').lower()
                tile = player.tile() if callable(player.tile) else player.tile
                if name and name != (self_name or '').lower() and on_training_site(area, tile) and near(here, tile, 8):
                    present[name] = self.seen.get(name, now)
        self.seen = present
        return len([since for since in present.values() if now - since >= 10000]) >= 2

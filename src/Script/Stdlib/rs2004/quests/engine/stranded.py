"""Ported from rs2b0t's src/bot/api/ai/quests/engine/stranded.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.combat import STAFF_RUNES
from rs2004.catalogs.record import Record
from rs2004.geometry import Tile
from rs2004.routeplan import teleports
from rs2004.walkgeom import wilderness_level_at

__all__ = ['STRAND_HOLD_MS', 'LEAVE_HOLD_MS', 'MAX_POCKET_CHAIN', 'TELEPORT_SENDS', 'tile_key', 'left_tile', 'bank_route_verdict', 'StrandLedger', 'pocket_at', 'pocket_quests', 'payable_teleports']

STRAND_HOLD_MS = 10 * 60000
LEAVE_HOLD_MS = 3 * 60000
MAX_POCKET_CHAIN = 4
LEFT_DISTANCE = 30
TELEPORT_SENDS = 3


def tile_key(tile):
    return f'{tile.x},{tile.z},{tile.level}'


def left_tile(from_, now):
    """Whether the account at `now` has left `from`: another level, or more than {@link LEFT_DISTANCE} tiles away."""
    return now.level != from_.level or max(abs(now.x - from_.x), abs(now.z - from_.z)) > LEFT_DISTANCE


# Why: `unreachable` is the planner's only answer that searched everything it could reach, while a timeout or a spent budget says nothing.
# Why: so a tile is stranded only when every bank asked answers it, and one other answer keeps the old failure path.
def bank_route_verdict(answers):
    """The verdict on the planner's answers to the nearest banks, in the order asked."""
    if len(answers) == 0:
        return 'unknown'
    if any([answer.ok for answer in answers]):
        return 'routable'
    return ('stranded' if all([not answer.ok and answer.reason == 'unreachable' for answer in answers]) else 'unknown')


class StrandLedger:
    """Tiles found stranded and ways out that failed, each held for a while from the tile it failed on."""
    _strand = None

    def __init__(self):
        self._leaves = {}

    def note(self, tile, why, now):
        self._strand = Record({'key': tile_key(tile), 'at': now, 'why': why})

    def held(self, tile, now):
        """Why the account is stranded where it stands, or null once it stands elsewhere or the hold has run out."""
        strand = self._strand
        return (strand.why if strand and strand.key == tile_key(tile) and now - strand.at < STRAND_HOLD_MS else None)

    def note_leave_failed(self, name, tile, now):
        self._leaves[name] = Record({'key': tile_key(tile), 'at': now})

    def leave_held(self, name, tile, now):
        failed = self._leaves.get(name)
        return failed is not None and failed.key == tile_key(tile) and now - failed.at < LEAVE_HOLD_MS

    def clear_leave(self, name):
        self._leaves.pop(name, None)


def pocket_at(modules, tile):
    for module in modules:
        for pocket in getattr(module, 'pockets', None) or []:
            if pocket.contains(tile):
                return pocket
    return None


def pocket_quests(modules, tile):
    active = set()
    for module in modules:
        resume = getattr(module, 'resume_at', None)
        if (resume and resume(tile)) or pocket_at([module], tile):
            active.add(module.record.id)
    return active


def payable_teleports(pack, inside=None, escape=False):
    """Return available spells, then one useful destination per piece of jewellery."""
    worn = set([name.lower() for name in pack.worn or []])
    supplied = set()
    for staff, runes in STAFF_RUNES.items():
        if staff.lower() in worn:
            for rune in runes:
                supplied.add(rune.lower())
    counts = pack.items._fields if isinstance(pack.items, Record) else pack.items
    spells = []
    jewels = []
    seen = set()
    for dest in teleports():
        family = dest['family']
        if family not in ['spell', 'jewellery']:
            continue
        point = dest['to']
        tile = Tile(point['x'], point['z'], point['level'])
        origin = dest.get('origin') or {}
        if pack.from_ and wilderness_level_at(pack.from_) > origin.get('maxWildernessLevel', 20):
            continue
        if not escape and (not left_tile(pack.from_, tile) or (inside and inside(tile))):
            continue
        hop = {'family': family, 'kind': 'teleport', 'teleport_id': dest['teleportId'], 'loc_name': dest['label'],
               'to_tile': tile, 'to_level': tile.level, 'action': 'Cast' if family == 'spell' else 'Rub'}
        if family == 'spell':
            needs = dest.get('requires') or {}
            if any([skill['name'] == 'magic' and pack.magic < skill['level'] for skill in needs.get('skills', [])]):
                continue
            if not all([pack.quest_done(req['quest']) for req in needs.get('quests', [])]):
                continue
            if all([item['name'].lower() in supplied or counts.get(item['name'].lower(), 0) >= item['count'] for item in needs.get('items', [])]):
                spells.append(hop)
        else:
            prefix = (dest.get('itemNameMatch') or [''])[0].lower()
            if prefix and prefix not in seen and any([prefix in name and qty > 0 for name, qty in counts.items()]):
                seen.add(prefix)
                jewels.append(hop)
    return spells + jewels

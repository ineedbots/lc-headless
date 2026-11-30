"""Bank travel spells adapted from rs2b0t's BankTeleport.ts (MIT)."""

from rs2004.bank import bank, banking
from rs2004.execution import event_signal
from rs2004.game import game, skills
from rs2004.geometry import Tile
from rs2004.items import inventory
from rs2004.routeplan import meets_requires, teleport_by_id, teleports, virtualize_with_items
from rs2004.traversal import NAV_PURE_WALK, execute_teleport_hop, traversal, world_state
from rs2004.walkgeom import resolve_danger_zones, wilderness_level_at

BANK_TELEPORT_OPTIONS = ['Off', 'Varrock', 'Falador', 'Camelot', 'Ardougne']


def bank_teleport_spec(name):
    spell = teleport_by_id(name.strip().lower())
    return spell if spell is not None and spell.get('family') == 'spell' else None


def bank_teleport_supplies(name):
    spell = bank_teleport_spec(name)
    return [{'item': row['name'], 'count': row['count']} for row in (spell or {}).get('requires', {}).get('items', [])]


def origin_allowed(spell, here):
    return here is not None and wilderness_level_at(here) <= spell.get('origin', {}).get('maxWildernessLevel', 20)


def unlocked(name):
    spell = bank_teleport_spec(name)
    if spell is None:
        return False
    requires = {k: v for k, v in spell.get('requires', {}).items() if k != 'items'}
    state = world_state()
    state['skills'] = {k: skills.effective(k) for k in state['skills']}
    return meets_requires(requires, state)[0]


def _hop(spell):
    return {'kind': 'teleport', 'family': 'spell', 'teleport_id': spell['teleportId'], 'loc_name': spell['label'],
            'action': 'Cast', 'to_tile': [spell['to']['x'], spell['to']['z']], 'to_level': spell['to']['level']}


def stock(name):
    if event_signal.pending() or not bank.is_open() or not unlocked(name):
        return False
    needs = bank_teleport_supplies(name)
    if any([inventory.count(n['item']) + bank.count(n['item']) < n['count'] for n in needs]):
        return False
    if sum([1 for n in needs if inventory.count(n['item']) == 0]) > inventory.free():
        return False
    result = yield from bank.set_note_mode(False)
    if not result:
        return False
    for need in needs:
        missing = need['count'] - inventory.count(need['item'])
        if event_signal.pending():
            return False
        if missing > 0:
            taken = yield from bank.withdraw_x(need['item'], missing)
            if not taken:
                return False
    return all([inventory.count(n['item']) >= n['count'] for n in needs])


def cast(name, log, leave_deep_wilderness=False):
    spell = bank_teleport_spec(name)
    here = game.tile()
    if spell is None or here is None or event_signal.pending() or not unlocked(name):
        return False
    dest = Tile(spell['to']['x'], spell['to']['z'], spell['to']['level'])
    if here.level == dest.level and here.distance_to(dest) < 40:
        return False
    if any([inventory.count(n['item']) < n['count'] for n in bank_teleport_supplies(name)]):
        return False
    if not origin_allowed(spell, here) and leave_deep_wilderness and here.level == 0 and 3520 <= here.z < 4000:
        result = yield from traversal.walk_resilient(Tile(here.x, 3660, 0), radius=3, attempts=3, timeout_ms=120000, log=log, **NAV_PURE_WALK)
        if not result:
            return False
        here = game.tile()
    if event_signal.pending() or not origin_allowed(spell, here):
        return False
    landed = yield from execute_teleport_hop(_hop(spell), log)
    if not landed:
        log(f'{name} teleport unavailable; walking to the bank')
    return landed


def depart(to, keep=None, avoid_zones=None, log=None):
    """Close the bank, using a legal selected spell when worthwhile; roll back only added runes on failure."""
    say = log if log is not None else lambda message: None
    here = game.tile()
    if here is None or here.distance_to(to) <= 12 or event_signal.pending():
        result = yield from bank.close()
        return result
    available = {}
    for name in ['Law rune', 'Air rune', 'Earth rune', 'Water rune', 'Fire rune']:
        reserve = max([n['count'] for n in (keep or []) if n['item'].lower() == name.lower()] or [0])
        available[name] = max(0, bank.count(name) - max(0, reserve - inventory.count(name)))
    allowed = []
    for spell in teleports():
        name = spell['teleportId']
        if spell.get('family') != 'spell' or not unlocked(name) or not origin_allowed(spell, here):
            continue
        needs = bank_teleport_supplies(name)
        if all([available.get(n['item'], 0) >= n['count'] for n in needs]) and sum([1 for n in needs if not inventory.count(n['item'])]) <= inventory.free():
            allowed.append(name)
    if not allowed:
        result = yield from bank.close()
        return result
    zones = resolve_danger_zones(avoid_zones, True, game.combat_level(), here, to)
    path = traversal._request(here, to, 1200000, {'use_teleports': True, 'allow_teleport_ids': allowed}, True, zones, virtualize_with_items(world_state(), available))
    hops = [w['transport'] for w in path.get('waypoints', []) if w.get('transport') and w['transport'].get('teleport_id')]
    hop = hops[0] if path.get('ok') and hops else None
    if hop is None or hop['teleport_id'] not in allowed:
        result = yield from bank.close()
        return result
    needs = bank_teleport_supplies(hop['teleport_id'])
    before = {n['item']: inventory.count(n['item']) for n in needs}
    for need in needs:
        if event_signal.pending():
            break
        taken = yield from bank.withdraw_x(need['item'], need['count'])
        if not taken:
            break
    ready = not event_signal.pending() and all([inventory.count(n['item']) >= before[n['item']] + n['count'] for n in needs])
    if ready:
        result = yield from bank.close()
        if not result:
            return False
        result = yield from execute_teleport_hop(hop, say)
        if result:
            return True
        result = yield from banking.open(prefer_nearby=True, avoid_zones=avoid_zones, log=say)
        if not result:
            return False
    for need in needs:
        extra = inventory.count(need['item']) - before[need['item']]
        item = inventory.first(need['item'])
        if extra > 0 and item is not None:
            deposited = yield from bank.deposit_x_by_id(item.id, extra)
            if not deposited:
                return False
    result = yield from bank.close()
    return result

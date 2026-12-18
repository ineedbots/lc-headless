"""Ported from rs2b0t's src/bot/api/ai/quests/fight/escape.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.quests.engine.stranded import payable_teleports
from rs2004.catalogs.record import Record

__all__ = ['ESCAPE_JEWELLERY', 'best_escape_jewellery', 'ESCAPE_DANGER_PERCENT', 'ESCAPE_SENDS', 'walk_out_risk', 'escape_teleports']

def charged(name, most_id, id_step, most):
    return [Record({'id': most_id + i * id_step, 'name': f'{name}({most - i})'}) for i in range(most)]


ESCAPE_JEWELLERY = list(charged('Ring of dueling', 2552, 2, 8)) + list(charged('Amulet of glory', 1712, -2, 4)) + list(charged('Games necklace', 3853, 2, 8))


def best_escape_jewellery(counts):
    """The best escape jewellery among counts keyed by object id, or null when there is none."""
    _v1 = ([jewel for jewel in ESCAPE_JEWELLERY if ((counts.get(jewel.id) if counts.get(jewel.id) is not None else 0)) > 0] or [None])[0]
    return (_v1 if _v1 is not None else None)


ESCAPE_DANGER_PERCENT = 30
ESCAPE_FEW_BITES = 2
ESCAPE_SENDS = 4


def walk_out_risk(r, plan):
    """Why the walk out of a left fight could kill, or null when walking is safe; a walk stays in reach for several more hits."""
    if plan == 'always':
        return 'the step leaves by teleport: its walk out is the danger'
    if r.max_hp <= 0 or r.hp <= 0:
        return None
    if r.peak_hit > 0 and r.hp <= r.peak_hit:
        return f'{r.hp}/{r.max_hp} hitpoints and its next hit, up to {r.peak_hit}, can kill'
    if r.food <= 0 and r.peak_hit > 0 and r.hp <= 2 * r.peak_hit:
        return f'{r.hp}/{r.max_hp} hitpoints with no food against hits of up to {r.peak_hit}: two can kill'
    if r.hp * 100 <= r.max_hp * ESCAPE_DANGER_PERCENT and r.food <= ESCAPE_FEW_BITES:
        return f'{r.hp}/{r.max_hp} hitpoints, under {ESCAPE_DANGER_PERCENT}%, with {r.food} bite(s) left'
    return None


def escape_teleports(pack):
    return payable_teleports(pack, escape=True)

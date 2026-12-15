"""Ported from rs2b0t's src/bot/api/ai/quests/engine/escapeKit.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record
from rs2004.quests.fight.escape import best_escape_jewellery

__all__ = ['ESCAPE_DRAWS', 'escape_draw']

ESCAPE_DRAWS = 2


def escape_draw(snap, step, bank=None):
    """Why: a deposit step banks the kit with everything else, so the jewellery is drawn again before the next fight that declares an escape."""
    if step.kind != 'fight' or not step.escape:
        return None
    if best_escape_jewellery((snap.inv_ids if snap.inv_ids is not None else {})) or not snap.bank_known or ((snap.free_slots if snap.free_slots is not None else 0)) < 1:
        return None
    jewel = best_escape_jewellery((snap.bank_ids if snap.bank_ids is not None else {}))
    return (Record({'kind': 'withdraw', 'items': [Record({'name': jewel.name, 'qty': 1, 'id': jewel.id})], 'bank': bank}) if jewel else None)

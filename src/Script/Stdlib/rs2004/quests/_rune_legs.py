"""Lightweight rune-leg selection adapted from rs2b0t (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

RUNE_LEGS = [Record({'id': 1079, 'name': 'Rune platelegs', 'slot': 'legs', 'defence': 40, 'ranged': 0}),
             Record({'id': 1093, 'name': 'Rune plateskirt', 'slot': 'legs', 'defence': 40, 'ranged': 0})]


def quest_rune_legs(snap, preferred):
    if preferred.lower() not in ['rune platelegs', 'rune plateskirt']:
        return None
    choices = sorted(RUNE_LEGS, key=lambda item: 0 if item.name.lower() == preferred.lower() else 1)
    for item in choices:
        if (snap.worn_ids is not None and item.id in snap.worn_ids) or item.name.lower() in snap.worn:
            return item
    for item in choices:
        count = snap.inv_ids.get(item.id) if snap.inv_ids is not None else None
        if (count if count is not None else snap.inv.get(item.name.lower(), 0)) > 0:
            return item
    if snap.bank_known:
        for item in choices:
            count = snap.bank_ids.get(item.id) if snap.bank_ids is not None else None
            if (count if count is not None else (snap.bank or {}).get(item.name.lower(), 0)) > 0:
                return item
    return choices[0]

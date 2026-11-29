"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/data.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['ID', 'SHADE_TIERS', 'KEY_CHESTS', 'chest_for_key', 'key_tier', 'reserve_key', 'spendable_keys', 'spendable_silver_keys']

ID = Record({
    'COINS': 995,
    'MAGIC_LOGS': 1513,
    'MAGIC_PYRE_LOGS': 3448,
    'TINDERBOX': 590,
    'FINE_CLOTH': 3470,
    'SWAMP_PASTE': 1941,
    'PYRE_EMPTY': 4093,
    'PYRE_LOGS': 4099,
    'PYRE_BONES': 4105,
    'ENTRANCE_LEFT': 4132,
    'ENTRANCE_RIGHT': 4133,
})
SHADE_TIERS = [
    Record({'name': 'Loar', 'remains': 3396, 'shadow': 1240, 'shade': 1241, 'access_tier': -1}),
    Record({'name': 'Phrin', 'remains': 3398, 'shadow': 1243, 'shade': 1244, 'access_tier': 0}),
    Record({'name': 'Riyl', 'remains': 3400, 'shadow': 1245, 'shade': 1246, 'access_tier': 1}),
    Record({'name': 'Asyn', 'remains': 3402, 'shadow': 1247, 'shade': 1248, 'access_tier': 2}),
    Record({'name': 'Fiyr', 'remains': 3404, 'shadow': 1249, 'shade': 1250, 'access_tier': 3}),
]
METALS = ['bronze', 'steel', 'black', 'silver']
COLOURS = ['red', 'brown', 'crimson', 'black', 'purple']
_flat1 = []
for tier, metal in enumerate(METALS):
    _flat1.extend([(Record({
    'id': 3450 + tier * 5 + trim,
    'chest_id': 4111 + tier * 5 + trim,
    'tier': tier,
    'metal': metal,
    'colour': colour,
})) for trim, colour in enumerate(COLOURS)])


KEY_CHESTS = _flat1


def chest_for_key(id):
    return (([key for key in KEY_CHESTS if key.id == id] or [None])[0] if ([key for key in KEY_CHESTS if key.id == id] or [None])[0] is not None else None)


def key_tier(id):
    return ((chest_for_key(id).tier if chest_for_key(id) is not None else None) if (chest_for_key(id).tier if chest_for_key(id) is not None else None) is not None else -1)


def reserve_key(counts):
    tier = max([-1] + [key.tier for key in KEY_CHESTS if counts.get(key.id, 0) > 0])
    for key in KEY_CHESTS:
        if key.tier == tier and counts.get(key.id, 0) > 0:
            return key.id
    return None


def spendable_keys(counts):
    reserved = reserve_key(counts)
    return [Record({'id': key.id, 'count': counts.get(key.id, 0) - int(key.id == reserved)})
            for key in KEY_CHESTS if counts.get(key.id, 0) > int(key.id == reserved)]


def spendable_silver_keys(counts):
    return [key for key in spendable_keys(counts) if key_tier(key.id) == 3]

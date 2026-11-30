"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/policy.ts (MIT, see thirdparty/rs2b0t)."""

__all__ = ['OIL', 'OLIVE', 'FOOD', 'FOOD_LOAD', 'BATCH', 'COIN_LOW', 'COIN_TARGET', 'oil_doses', 'combine_pair', 'should_start_wall']

OIL = [3430, 3432, 3434, 3436]
OLIVE = [3422, 3424, 3426, 3428]
FOOD = 379
FOOD_LOAD = 12
TRAVEL_FOOD_LOAD = 8
BATCH = 8
COIN_LOW = 3000
COIN_TARGET = 10000


def oil_doses(stock, ids=None):
    if ids is None:
        ids = OIL
    return sum([stock.get(id, 0) * (4 - i) for i, id in enumerate(ids)])


def combine_pair(items, ids=None):
    if ids is None:
        ids = OIL
    partial = [item for item in items if (item.id in ids[1:])]
    return ([partial[0].slot, partial[1].slot] if len(partial) >= 2 else None)


def should_start_wall(current, next_, animating, in_combat, idle):
    return not in_combat and (current != next_ or (not animating and idle >= 3))

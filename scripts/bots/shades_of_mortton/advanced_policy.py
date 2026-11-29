"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/advanced-policy.ts (MIT, see thirdparty/rs2b0t)."""

__all__ = ['expedition_tier', 'hunt_batch', 'burn_batch']

from rs2004.mortton.data import reserve_key, key_tier


def expedition_tier(stock):
    _v1 = reserve_key(stock)
    return min(4, key_tier((_v1 if _v1 is not None else -1)) + 1)


def hunt_batch(target, remains, pyres, free, food, protected_combat, reserve=5):
    if not protected_combat and food < 2:
        return 0
    return max(0, min(target - remains, pyres - remains, free - reserve))


def burn_batch(remains, logs, notes, free):
    return max(0, min(remains, logs + min(5, notes, max(0, free - 2))))

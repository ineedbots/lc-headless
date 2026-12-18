"""Ported from rs2b0t's src/bot/api/ai/quests/defs/scorpcatcher/supplies.ts (MIT, see thirdparty/rs2b0t)."""

import math
from rs2004.quests.engine.types import quest_step
from rs2004.catalogs.combat import food_heal_amount
from rs2004.catalogs.record import Record
from rs2004.quests.defs.scorpcatcher.areas import ANTIPOISON_DOSES, ANTIPOISON_GP, ANTIPOISON_SHOP, SC_ITEM

__all__ = ['TAVERLEY_FOOD_HP', 'TAVERLEY_FOODS', 'food_heal_held', 'taverley_supplies']

TAVERLEY_FOOD_HP = 100
TAVERLEY_FOODS = ['Lobster', 'Swordfish', 'Tuna', 'Shark', 'Bass']
UNDERGROUND_Z = 6400


def food_heal_held(counts, foods):
    """Hitpoints the named foods in these counts heal between them."""
    total = 0
    for food in set([name.lower() for name in foods]):
        _v1 = (counts.get(food) if counts is not None else None)
        total += ((_v1 if _v1 is not None else 0)) * food_heal_amount(food)
    return total


def held_dose(snap):
    return any([((snap.inv.get(dose.lower()) if snap.inv.get(dose.lower()) is not None else 0)) > 0 for dose in ANTIPOISON_DOSES])


def food_draw(snap, foods, short):
    """The banked food that heals most per bite, and how many of it close the gap to the floor."""
    banked = sorted([name for name in foods if (((snap.bank.get(name.lower()) if snap.bank is not None else None) if (snap.bank.get(name.lower()) if snap.bank is not None else None) is not None else 0)) > 0], key=lambda b: food_heal_amount(b), reverse=True)
    best = banked[0] if banked else None
    if best is None:
        return None
    _v2 = (snap.bank.get(best.lower()) if snap.bank is not None else None)
    qty = min(math.ceil(short / food_heal_amount(best)), (_v2 if _v2 is not None else 0))
    return Record({'name': best, 'qty': qty})


# Why: the leg crosses the Black Demons' hall, 8 `poisonspider` (poison severity 27) and the blue dragon corridor with no teleport out; an account that went in with a lobster and no cure died of the poison on the way home.
# Why: checked above ground only, where the bank is a walk; a run restarted underground carries on as before.
def taverley_supplies(snap, foods):
    """What the pack still needs before the Taverley leg: the food floor from the bank, then an antipoison dose from the bank, else from the Karamja store. Null once both are held, or below ground. No food anywhere waits, so the engine parks the quest rather than run the leg hungry."""
    _v3 = (snap.tile.z if snap.tile is not None else None)
    if ((_v3 if _v3 is not None else 0)) >= UNDERGROUND_Z:
        return None
    short = TAVERLEY_FOOD_HP - food_heal_held(snap.inv, foods)
    cured = held_dose(snap)
    if short <= 0 and cured:
        return None
    if snap.bank_known != True:
        return Record({'kind': 'scan_bank'})
    if short > 0:
        draw = food_draw(snap, foods, short)
        if draw is None:
            return quest_step('wait', reason=f'no food in the bank for the Taverley leg: {TAVERLEY_FOOD_HP} hitpoints of it are needed past the poison spiders')
        return Record({'kind': 'withdraw', 'items': [draw]})
    banked = ([dose for dose in ANTIPOISON_DOSES if (((snap.bank.get(dose.lower()) if snap.bank is not None else None) if (snap.bank.get(dose.lower()) if snap.bank is not None else None) is not None else 0)) > 0] or [None])[0]
    if banked is not None:
        return Record({'kind': 'withdraw', 'items': [Record({'name': banked, 'qty': 1})]})
    return Record({'kind': 'buy', 'item': SC_ITEM.ANTIPOISON, 'qty': 1, 'shop': ANTIPOISON_SHOP, 'est_gp': ANTIPOISON_GP})

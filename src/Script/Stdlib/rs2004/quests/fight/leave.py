"""Ported from rs2b0t's src/bot/api/ai/quests/fight/leave.ts (MIT, see thirdparty/rs2b0t)."""


__all__ = ['LEAVE_UNPRICED', 'LEAVE_HARD_RATE', 'over_price', 'leave_on_rate', 'threatened', 'priced_loss_per_minute']

from rs2004.quests.fight.melee import DEFAULT_ATTACK_TICKS, foe_attack_parts
from rs2004.quests.fight.model import FIGHT_INCOMING_SCALE
LEAVE_OVER_PRICE = 2
LEAVE_OVER_FLOOR = 15
LEAVE_UNPRICED = 45
LEAVE_HARD_RATE = 120
LEAVE_FOOD_FLOOR = 3
TICKS_A_MINUTE = 100


def over_price(rate, priced):
    """Whether a loss rate in hitpoints a minute is over the price by the margin; a price of 0 is no price."""
    if priced <= 0:
        return rate > LEAVE_UNPRICED
    return rate > max(LEAVE_OVER_PRICE * priced, priced + LEAVE_OVER_FLOOR)


def leave_on_rate(rate, priced, hp, max_hp, food):
    """Why: an opening burst runs over the price while the account is still healthy, so over the price leaves only when it threatens the account."""
    if rate <= 0 or not over_price(rate, priced):
        return False
    return threatened(rate, hp, max_hp, food)


def threatened(rate, hp, max_hp, food):
    """A rate the bites cannot keep up with, hitpoints under half, or the food nearly gone."""
    if rate > LEAVE_HARD_RATE or max_hp <= 0:
        return True
    return hp * 2 < max_hp or food < LEAVE_FOOD_FLOOR


def priced_loss_per_minute(foe, fighter, prayer=None):
    """Hitpoints a minute the foe is expected to take, with the held protection stopping the attacks it covers."""
    parts = foe_attack_parts(foe, fighter)
    lands = (foe.zap.lands if foe.zap is not None else None)
    melee = (0 if prayer == 'melee' else parts.melee)
    zap = (0 if (prayer == 'magic' and ((lands if lands is not None else 'magic')) == 'magic') or (prayer == 'missiles' and lands == 'ranged') else parts.zap)
    ticks = (foe.attack_ticks if foe.attack_ticks > 0 else DEFAULT_ATTACK_TICKS)
    return (melee + zap) * FIGHT_INCOMING_SCALE * TICKS_A_MINUTE / ticks

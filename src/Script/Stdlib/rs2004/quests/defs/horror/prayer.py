"""Ported from rs2b0t's src/bot/api/ai/quests/defs/horror/prayer.ts (MIT, see thirdparty/rs2b0t)."""

import math
from rs2004.catalogs.record import Record

__all__ = ['PRAYER_DOSES', 'MAX_FIGHT_DOSES', 'prayer_dose_points', 'count_doses', 'doses_for', 'dose_draw', 'MELEE_PRAYER_LEVEL', 'MISSILES_PRAYER_LEVEL', 'kill_ticks', 'fight_prayer_need', 'should_drink', 'TOP_UP_SLACK', 'should_top_up_eat']

# Why: the junior and the mother are both summoned by talking to Jossik, and the junior's death spawns the mother at once (`horror_dagannoth.rs2` queue_defeat_dagjr -> spawn_dagmother), so the bar has to cover both before the first talk.
PRAYER_DOSES = [
    Record({'id': 2434, 'doses': 4, 'name': 'Prayer potion(4)'}),
    Record({'id': 139, 'doses': 3, 'name': 'Prayer potion(3)'}),
    Record({'id': 141, 'doses': 2, 'name': 'Prayer potion(2)'}),
    Record({'id': 143, 'doses': 1, 'name': 'Prayer potion(1)'}),
]
MAX_FIGHT_DOSES = 12


def prayer_dose_points(level):
    """Points one dose restores: consume_effects.dbrow prayer_potion_effect is `stat_heal prayer 7 and 25%`."""
    return 7 + (level // 4)


def count_doses(ids):
    """Every prayer potion dose in a stack of item counts, (4) to (1)."""
    return sum([(((ids.get(p.id) if ids is not None else None) if (ids.get(p.id) if ids is not None else None) is not None else 0)) * p.doses for p in PRAYER_DOSES])


def doses_for(need, points, level):
    """Doses beside a bar of `points` for bar + doses x dose to reach need; 0 when the bar alone holds it."""
    per = prayer_dose_points(level)
    short = need - max(points, 0)
    return (0 if short <= 0 else math.ceil(short / per))


# Why: part-drunk potions go first so the bank's loose doses are spent before a full potion is opened; (4)s cover the rest.
def dose_draw(short, bank):
    """The bank's potions for `short` doses, part-drunk first, and how many doses the bank could not cover."""
    order = list(PRAYER_DOSES[1:]) + [PRAYER_DOSES[0]]
    lines = []
    left = short
    for p in order:
        if left <= 0:
            break
        _v1 = bank.get(p.id)
        take = min((_v1 if _v1 is not None else 0), math.ceil(left / p.doses))
        if take > 0:
            lines.append(Record({'name': p.name, 'qty': take, 'id': p.id}))
            left -= take * p.doses
    return Record({'lines': lines, 'missing': max(left, 0)})


MELEE_PRAYER_LEVEL = 43
MISSILES_PRAYER_LEVEL = 40
DRAIN_TICKS = 5
MARGIN = 1.5
CAST_TICKS = 6
SPAWN_TICKS = 4
HITPOINTS = 120
LEAVE_POINTS = 3
MOTHER_DEF_ROLL = 1140
JUNIOR_DEF_ROLL = 640
# Why: `fight.ts` casts one tier for every element, so these are its tiers' maxima (Wind, Water, Earth, Fire); the junior only ever gets Wind.
TIER_MAX = [
    Record({'level': 59, 'max': [13, 14, 15, 16]}),
    Record({'level': 35, 'max': [9, 10, 11, 12]}),
    Record({'level': 13, 'max': [2, 4, 6, 8]}),
]


def roll_chance(att, def_):
    """The content's hit roll: randominc(attack) > randominc(defence)."""
    return (1 - (def_ + 2) / (2 * (att + 1)) if att > def_ else att / (2 * (def_ + 1)))


def kill_ticks(magic, junior_first):
    """Expected ticks to kill the junior (`juniorFirst`) or the mother at a Magic level, or null when nothing castable hurts her."""
    tier = ([t for t in TIER_MAX if magic >= t.level] or [None])[0]
    if not tier:
        return None
    chance = roll_chance((magic + 8) * 64, (JUNIOR_DEF_ROLL if junior_first else MOTHER_DEF_ROLL))
    # Why: the mother takes spells in 4 of her 6 colours, the junior in all of its one.
    hit = (tier.max[0] if junior_first else sum([b for b in tier.max]) / len(tier.max))
    per_tick = chance * hit / 2 / CAST_TICKS * ((1 if junior_first else 4 / 6))
    return SPAWN_TICKS + math.ceil(HITPOINTS / per_tick)


def fight_prayer_need(magic, prayer_level, junior_first):
    """Prayer points the fights still ahead take: the mother under Protect from Missiles, and at stage 4 the junior before her under Protect from Melee. 0 for a fight the account cannot pray through; a melee weapon only shortens it."""

    def points(ticks):
        return (0 if ticks is None else math.ceil(ticks * MARGIN / DRAIN_TICKS))

    need = (points(kill_ticks(magic, False)) + LEAVE_POINTS if prayer_level >= MISSILES_PRAYER_LEVEL else 0)
    if junior_first and prayer_level >= MELEE_PRAYER_LEVEL:
        need += points(kill_ticks(magic, True))
    return need


def should_drink(points, level):
    """Drink a dose while it fits the bar whole, and always below 4 points."""
    return level > 0 and (points < 4 or points + prayer_dose_points(level) <= level)


TOP_UP_SLACK = 5


def should_top_up_eat(hp, max_hp):
    return max_hp > 0 and max_hp - hp > TOP_UP_SLACK

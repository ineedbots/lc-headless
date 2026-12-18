"""Ported from rs2b0t's src/bot/api/ai/quests/fight/model.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.combat import MIN_EAT_HP, food_forms, food_heal_amount, runes_per_cast
from rs2004.catalogs.record import Record
from rs2004.quests.prayer import PRAYER_FLOOR, PROTECT_LEVEL

__all__ = ['FIGHT_INCOMING_SCALE', 'FIGHT_MAX_TICKS', 'BITE_TICKS', 'CAST_TICKS', 'PRAYER_DRAIN_TICKS', 'FOE_EAT_MAX_HITS', 'SPELL_MAX_HIT', 'pick_bite', 'simulate_fight', 'prayer_dose_points', 'spare_bites', 'judge_fight', 'foe_eat_line', 'fight_start_hp', 'food_bites', 'food_pool_heal', 'cast_plan', 'melee_phase', 'spells_of', 'melee_odds']

from rs2004.quests.fight.melee import DEFAULT_ATTACK_TICKS, foe_attack_parts, foe_peak_hit, melee_exchange
FIGHT_INCOMING_SCALE = 1.25
FIGHT_MAX_TICKS = 1000
BITE_TICKS = 3
EAT_GAP_TICKS = 2
CAST_TICKS = 5
CAST_DAMAGE_DIVISOR = 2.6
PRAYER_DRAIN_TICKS = 5
FOE_EAT_MAX_HITS = 2
SPELL_MAX_HIT = {
    'Wind Strike': 2,
    'Water Strike': 4,
    'Earth Strike': 6,
    'Fire Strike': 8,
    'Wind Bolt': 9,
    'Water Bolt': 10,
    'Earth Bolt': 11,
    'Fire Bolt': 12,
    'Wind Blast': 13,
    'Water Blast': 14,
    'Earth Blast': 15,
    'Fire Blast': 16,
    'Wind Wave': 17,
    'Water Wave': 18,
    'Earth Wave': 19,
    'Fire Wave': 20,
}


def pick_bite(bites, hp, max_hp, eat_line=0):
    """The host's sustain pick: the first bite that heals without overheal, else any bite at the emergency floor or the eat line."""
    if len(bites) == 0:
        return -1
    fits = ([_i for _i, heal in enumerate(bites) if hp + heal <= max_hp] or [-1])[0]
    if fits >= 0:
        return fits
    return (0 if hp <= MIN_EAT_HP or hp <= (eat_line or 0) else -1)


def simulate_fight(input):
    """Plays a fight tick by tick on expected values, eating and drinking by the host's rules."""
    scale = (input.scale if input.scale and input.scale > 0 else FIGHT_INCOMING_SCALE)
    max_ticks = (input.max_ticks if input.max_ticks and input.max_ticks > 0 else FIGHT_MAX_TICKS)
    foe_ticks = (input.foe.attack_ticks if input.foe.attack_ticks > 0 else DEFAULT_ATTACK_TICKS)
    parts = foe_attack_parts(input.foe, input.fighter)
    extra = ((input.extra if input.extra is not None else 0)) * scale
    max_hp = (input.max_hp if input.max_hp > 0 else input.hp)
    bites = list(input.bites)
    _merged1 = {}
    for _k, _v in (input.prayer._fields if isinstance(input.prayer, Record) else (input.prayer or {})).items():
        _merged1[_k] = _v
    prayer = (Record(_merged1) if input.prayer else None)
    protects = prayer is not None and prayer.level >= PROTECT_LEVEL['melee']
    foe_hp = (input.foe_hp if input.foe_hp and input.foe_hp > 0 else input.foe.hitpoints)
    hp = input.hp
    phase = 0
    next_act = 1
    eat_ready = 0
    prayed_ticks = 0
    res = Record({
        'won': False,
        'ticks': 0,
        'min_hp': hp,
        'end_hp': hp,
        'bites_used': 0,
        'bites_left': bites,
        'done': [0 for _x in input.phases],
        'prayer_left': prayer,
    })
    for t in range(1, max_ticks + 1):
        res.ticks = t
        bite = (pick_bite(bites, hp, max_hp, input.eat_line) if t >= eat_ready else -1)
        if bite >= 0:
            hp = min(hp + bites.pop(bite), max_hp)
            res.bites_used += 1
            eat_ready = t + EAT_GAP_TICKS
            next_act = max(next_act, t) + BITE_TICKS
        else:
            if protects and prayer.points <= PRAYER_FLOOR and prayer.doses > 0:
                prayer.points = min(prayer.points + prayer_dose_points(prayer.level), prayer.level)
                prayer.doses -= 1
            if t >= next_act and phase < len(input.phases):
                p = input.phases[phase]
                foe_hp -= p.per_action
                res.done[phase] += 1
                next_act = t + max(p.action_ticks, 1)
                if p.actions > 0 and res.done[phase] >= p.actions:
                    phase += 1
        if foe_hp <= 0:
            res.won = True
            res.end_hp = hp
            return res
        praying = protects and prayer.points > 0
        if praying:
            prayed_ticks += 1
        if praying and prayed_ticks % PRAYER_DRAIN_TICKS == 0:
            prayer.points -= 1
        if t % foe_ticks == 0:
            hp -= ((parts.zap if praying else parts.melee + parts.zap)) * scale
        if not (praying and input.protect_extra):
            hp -= extra
        if t % foe_ticks == 0 or extra > 0:
            res.min_hp = min(res.min_hp, hp)
            if hp <= 0:
                res.end_hp = hp
                res.how = 'dies'
                return res
    res.end_hp = hp
    res.how = ('has nothing left to attack with' if phase >= len(input.phases) else 'runs out of time')
    return res


def prayer_dose_points(level):
    """`prayer_potion_effect`: 7 points and a quarter of the Prayer level."""
    return 7 + (level // 4)


def spare_bites(total):
    """A tenth of the bites, at least one, kept for the walk out."""
    return max(1, (total // 10))


def judge_fight(res, foe, bites):
    """A fight is safe when it is won, never under one peak hit, and leaves the spare bites."""
    peak = foe_peak_hit(foe)
    lowest = f'{res.min_hp:.0f}'
    if not res.won:
        return Record({
            'ok': False,
            'why': f'the model has the account lose to {foe.name}: it {res.how} after {res.ticks} ticks having eaten {res.bites_used} of {bites} bites (lowest {lowest} hitpoints)',
        })
    if res.min_hp < peak:
        return Record({
            'ok': False,
            'why': f'the model has the account at {lowest} hitpoints at the worst of the fight with {foe.name}, under its hardest hit ({peak})',
        })
    if bites == 0:
        return Record({
            'ok': False,
            'why': f'the pack holds no food: the model has the account beat {foe.name} without eating (lowest {lowest} hitpoints) but no bite is left for the walk out',
        })
    if bites - res.bites_used < spare_bites(bites):
        return Record({
            'ok': False,
            'why': f'the model uses {res.bites_used} of the {bites} bites against {foe.name} and keeps none for the walk out',
        })
    return Record({'ok': True, 'why': ''})


def foe_eat_line(base, peak_hit, max_hp):
    """Eat at twice the foe's peak hit, never under `base` and never over three quarters of max HP."""
    if base <= 0:
        return base
    line = max(base, FOE_EAT_MAX_HITS * peak_hit)
    return (min(line, max(base, (max_hp * 3 // 4))) if max_hp > 0 else line)


def fight_start_hp(max_hp, peak_hit):
    """Start a fight with four peak hits and four fifths of max HP, whichever is more, capped at max HP."""
    if max_hp <= 0:
        return 0
    return min(max_hp, max((max_hp * 8 // 10), 4 * peak_hit))


def bites_in(name):
    """Bites left in one held item: a cake is three, a 2/3 cake two."""
    key = name.lower()
    for parent in [
        'cake',
        'chocolate cake',
        'plain pizza',
        'meat pizza',
        'anchovy pizza',
        'pineapple pizza',
        'redberry pie',
        'meat pie',
        'apple pie',
    ]:
        forms = food_forms(parent)
        at = (forms.index(key) if key in forms else -1)
        if at >= 0:
            return len(forms) - at
    return 1


def food_bites(inv, foods):
    """Each bite's heal, food by food in the policy's order, from inventory counts keyed by lowercase name."""
    out = []
    seen = set()
    for food in foods:
        for form in food_forms(food):
            if (form in seen):
                continue
            seen.add(form)
            _v2 = inv.get(form)
            n = ((_v2 if _v2 is not None else 0)) * bites_in(form)
            for i in range(n):
                out.append(food_heal_amount(form))
    return out


def food_pool_heal(inv, foods):
    return sum([heal for heal in food_bites(inv, foods)])


def cast_plan(stock, wielded, magic, choose, max_casts):
    """The casts a rune stock pays for, asking the chooser before each cast; the stock is not changed."""
    left = {_k: _v for _k, _v in stock.items()}
    plan = []
    for c in range(max_casts):
        spell = choose(magic, lambda rune: (left.get(rune.lower()) if left.get(rune.lower()) is not None else 0), list(wielded))
        costs = (runes_per_cast(spell, list(wielded)) if spell else None)
        if not spell or not costs or SPELL_MAX_HIT.get(spell) is None:
            break
        runes = {cost['rune'].lower(): cost['count'] for cost in costs}
        for rune, count in runes.items():
            _v4 = left.get(rune)
            left[rune] = ((_v4 if _v4 is not None else 0)) - count
        last = (plan[-1] if len(plan) > 0 else None)
        if (last.name if last is not None else None) == spell:
            last.actions += 1
            continue
        plan.append(Record({
            'name': spell,
            'per_action': SPELL_MAX_HIT.get(spell) / CAST_DAMAGE_DIVISOR,
            'action_ticks': CAST_TICKS,
            'actions': 1,
            'runes': runes,
        }))
    return plan


def melee_phase(p, foe):
    """The account's swing as an unlimited phase; null when it cannot hurt the foe."""
    if p.attack <= 0 or p.strength <= 0:
        return None
    x = melee_exchange(p, foe)
    if x.our_per_swing <= 0:
        return None
    return Record({
        'name': 'melee',
        'per_action': x.our_per_swing,
        'action_ticks': max((p.attack_ticks if p.attack_ticks is not None else DEFAULT_ATTACK_TICKS), DEFAULT_ATTACK_TICKS),
        'actions': 0,
    })


def spells_of(plan):
    names = [f'{p.actions} {p.name}' for p in [p for p in plan if p.name != 'melee']]
    return (', then '.join(names) if len(names) > 0 else 'no spell')


def melee_odds(foe, p, hp, max_hp, foe_hp, bites, eat_line=None):
    """Whether the swing alone finishes a foe from where the fight stands, with the judge's margins."""
    swing = melee_phase(p, foe)
    if not swing:
        return Record({'ok': False, 'why': f'no swing to finish {foe.name} with (Attack {p.attack}, Strength {p.strength})'})
    res = simulate_fight(Record({
        'foe': foe,
        'fighter': p,
        'hp': hp,
        'max_hp': max_hp,
        'foe_hp': foe_hp,
        'phases': [swing],
        'bites': bites,
        'eat_line': eat_line,
    }))
    verdict = judge_fight(res, foe, len(bites))
    if verdict.ok:
        return verdict
    return Record({
        'ok': False,
        'why': f'meleeing {foe.name} from {hp} hitpoints at Attack {p.attack}, Strength {p.strength}, Defence {p.defence}: {verdict.why}',
    })

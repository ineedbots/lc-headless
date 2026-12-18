"""Ported from rs2b0t's src/bot/api/ai/quests/fight/chain.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['fight_chain']

from rs2004.quests.fight.model import cast_plan, judge_fight, melee_phase, simulate_fight
DEFAULT_MAX_CASTS = 400


def fight_chain(foes, fighter, hp, max_hp, bites, first_foe_hp=None, casts=None, melee_after_casts=None, eat_line=None, extra=None, protect_extra=None, prayer=None):
    """Prices foes fought one after the other with one pack, topping up between them by the host's rule."""
    odds = Record({'ok': True, 'judged': False, 'why': '', 'sims': []})

    get_fighter = fighter

    def fighter_for(foe):
        return ((get_fighter(foe) if callable(get_fighter) else get_fighter))

    first = foes[0] if foes else None
    if max_hp <= 0 or not first:
        return odds
    probe = fighter_for(first)
    if (probe.magic <= 0 if casts else probe.attack <= 0 or probe.strength <= 0):
        return odds
    odds.judged = True
    hp = (hp if hp > 0 else max_hp)
    bites = list(bites)
    pack_bites = len(bites)
    _v1 = (casts.runes if casts is not None else None)
    stock = _v1._fields if isinstance(_v1, Record) else _v1
    runes = {k: v for k, v in stock.items()} if stock else {}
    for i, foe in enumerate(foes):
        def fits():
            return ([_i for _i, heal in enumerate(bites) if hp + heal <= max_hp] or [-1])[0]

        b = fits()
        while b >= 0:
            hp += bites.pop(b)
            b = fits()
        fighter = fighter_for(foe)
        phases = (cast_plan(runes, casts.wielded, max(fighter.magic, 1), casts.choose, (casts.max_casts if casts.max_casts is not None else DEFAULT_MAX_CASTS)) if casts else [])
        swing = (melee_phase(fighter, foe) if not casts or melee_after_casts else None)
        if swing:
            phases.append(swing)
        res = simulate_fight(Record({
            'foe': foe,
            'fighter': fighter,
            'hp': hp,
            'max_hp': max_hp,
            'foe_hp': (first_foe_hp if i == 0 else None),
            'phases': phases,
            'bites': bites,
            'eat_line': (eat_line(foe) if eat_line is not None else None),
            'extra': extra,
            'protect_extra': protect_extra,
            'prayer': prayer,
        }))
        odds.sims.append(res)
        verdict = judge_fight(res, foe, len(bites))
        if not verdict.ok:
            where = (f'foe {i + 1} of {len(foes)} ({len(bites)} of the pack\'s {pack_bites} bites left after the earlier ones): ' if len(foes) > 1 else '')
            _merged2 = {}
            for _k, _v in (odds._fields if isinstance(odds, Record) else odds).items():
                _merged2[_k] = _v
            for _k, _v in {'ok': False, 'why': where + verdict.why}.items():
                _merged2[_k] = _v
            return Record(_merged2)
        for pi, n in enumerate(res.done):
            for rune, per in (phases[pi].runes._fields.items() if phases[pi].runes is not None else []):
                _v3 = runes.get(rune)
                runes[rune] = max(((_v3 if _v3 is not None else 0)) - per * n, 0)
        bites = res.bites_left
        hp = round(res.end_hp)
        prayer = res.prayer_left
    return odds

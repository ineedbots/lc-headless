"""Ported from rs2b0t's src/bot/api/ai/quests/fight/melee.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['DEFAULT_ATTACK_TICKS', 'roll_hit', 'foe_max_hit', 'foe_peak_hit', 'foe_zap_hit', 'foe_attack_parts', 'foe_per_attack', 'our_hit_chance', 'melee_exchange', 'foe_by_npc', 'worn_bonuses', 'fighter_vs']

from rs2004.quests.fight.itembonusdb import ITEM_BONUS_DB
from rs2004.quests.fight.npccombatdb import NPC_COMBAT_DB
DEFAULT_ATTACK_TICKS = 4
STYLES = ['stab', 'slash', 'crush']


def roll_hit(attack, defence):
    """The chance randominc(attack) beats randominc(defence), the content's hit roll."""
    if attack <= 0:
        return 0
    n = attack + 1
    m = defence + 1
    return (1 - (m + 1) / (2 * n) if n > m else (n - 1) / (2 * m))


def foe_max_hit(foe):
    """`npc_melee_maxhit`: strength plus the style's 9, scaled by the strength bonus."""
    return (((foe.strength + 9) * (foe.strength_bonus + 64) + 320) // 640)


def foe_peak_hit(foe):
    """The hardest single hit the foe can land, melee or zap."""
    _v1 = (foe.zap.max if foe.zap is not None else None)
    return max(foe_max_hit(foe), (_v1 if _v1 is not None else 0))


def defence_roll(p):
    return (p.defence + 8) * (((p.defence_bonus if p.defence_bonus is not None else 0)) + 64)


def foe_zap_hit(foe, p):
    """The chance one of the foe's zaps lands on the account."""
    _v2 = (foe.zap.lands if foe.zap is not None else None)
    lands = (_v2 if _v2 is not None else 'magic')
    if ((isinstance(lands, int) or isinstance(lands, float)) and not isinstance(lands, bool)):
        return lands
    if lands == 'sure':
        return 1
    if lands == 'ranged':
        return roll_hit((foe.ranged + 9) * 64, defence_roll(p))
    magic_defence = (((7 * p.magic + 3 * p.defence) // 10) + 8) * (((p.magic_defence_bonus if p.magic_defence_bonus is not None else 0)) + 64)
    return roll_hit((foe.magic + 9) * 64, magic_defence)


def foe_attack_parts(foe, p):
    """Expected damage of one foe attack, split so Protect from Melee can remove the melee part."""
    melee = roll_hit((foe.attack + 9) * (foe.attack_bonus + 64), defence_roll(p)) * foe_max_hit(foe) / 2
    if not foe.zap or foe.zap.max <= 0 or foe.zap.share <= 0:
        return Record({'melee': melee, 'zap': 0})
    share = foe.zap.share
    return Record({'melee': (1 - share) * melee, 'zap': share * foe_zap_hit(foe, p) * foe.zap.max / 2})


def foe_per_attack(foe, p):
    _o3 = foe_attack_parts(foe, p)
    melee = _o3.melee
    zap = _o3.zap
    return melee + zap


def our_hit_chance(p, foe):
    """The account's swing chance, in its best style when both sides carry per-style bonuses."""

    def roll(bonus, defence):
        return roll_hit((p.attack + 8) * (bonus + 64), (foe.defence + 9) * (defence + 64))

    if p.style_attack and foe.style_defence:
        return max([roll(getattr(p.style_attack, s), getattr(foe.style_defence, s)) for s in STYLES])
    return roll((p.attack_bonus if p.attack_bonus is not None else 0), foe.defence_bonus)


def melee_exchange(p, foe):
    our_ticks = (p.attack_ticks if p.attack_ticks and p.attack_ticks > 0 else DEFAULT_ATTACK_TICKS)
    their_ticks = (foe.attack_ticks if foe.attack_ticks > 0 else DEFAULT_ATTACK_TICKS)
    our_hit = our_hit_chance(p, foe)
    our_max_hit = (((p.strength + 8) * (((p.strength_bonus if p.strength_bonus is not None else 0)) + 64) + 320) // 640)
    our_per_swing = our_hit * our_max_hit / 2
    their_per_attack = foe_per_attack(foe, p)
    if our_per_swing <= 0:
        return Record({
            'our_hit_chance': our_hit,
            'our_max_hit': our_max_hit,
            'our_per_swing': our_per_swing,
            'their_per_attack': their_per_attack,
            'kill_ticks': float('inf'),
            'damage_taken': float('inf'),
        })
    kill_ticks = foe.hitpoints / our_per_swing * our_ticks
    return Record({
        'our_hit_chance': our_hit,
        'our_max_hit': our_max_hit,
        'our_per_swing': our_per_swing,
        'their_per_attack': their_per_attack,
        'kill_ticks': kill_ticks,
        'damage_taken': kill_ticks / their_ticks * their_per_attack,
    })


def foe_by_npc(id, zap=None):
    """The content's stats for an npc id, with any zap the config cannot express; null when it has none."""
    row = NPC_COMBAT_DB.get(id)
    if not row:
        return None
    style_defence = Record({'stab': row.stab_defence, 'slash': row.slash_defence, 'crush': row.crush_defence})
    return Record({
        'name': row.name,
        'attack': row.attack,
        'strength': row.strength,
        'defence': row.defence,
        'magic': row.magic,
        'ranged': row.ranged,
        'hitpoints': row.hitpoints,
        'attack_ticks': row.attack_rate,
        'attack_bonus': row.attack_bonus,
        'strength_bonus': row.strength_bonus,
        'defence_bonus': min(row.stab_defence, row.slash_defence, row.crush_defence),
        'style_defence': style_defence,
        'damage_type': row.damage_type,
        'zap': zap,
    })


def worn_bonuses(ids):
    """Sums the equipment bonuses of every worn item id; an unknown id adds nothing."""
    out = Record({
        'attack': Record({'stab': 0, 'slash': 0, 'crush': 0}),
        'defence': Record({'stab': 0, 'slash': 0, 'crush': 0, 'ranged': 0, 'magic': 0}),
        'strength': 0,
        'prayer': 0,
        'attack_ticks': DEFAULT_ATTACK_TICKS,
    })
    for id in ids:
        row = ITEM_BONUS_DB.get(id)
        if not row:
            continue
        out.attack.stab += row.stab_attack
        out.attack.slash += row.slash_attack
        out.attack.crush += row.crush_attack
        out.defence.stab += row.stab_defence
        out.defence.slash += row.slash_defence
        out.defence.crush += row.crush_defence
        out.defence.ranged += row.range_defence
        out.defence.magic += row.magic_defence
        out.strength += row.strength
        out.prayer += row.prayer
        if row.attack_rate is not None:
            out.attack_ticks = row.attack_rate
    return out


def fighter_vs(levels, worn, foe):
    """The account as this foe meets it: its armour against the foe's damage type, its weapon in every style."""
    _merged4 = {}
    for _k, _v in (levels._fields if isinstance(levels, Record) else levels).items():
        _merged4[_k] = _v
    for _k, _v in {
        'attack_bonus': max(worn.attack.stab, worn.attack.slash, worn.attack.crush),
        'style_attack': worn.attack,
        'strength_bonus': worn.strength,
        'defence_bonus': getattr(worn.defence, foe.damage_type),
        'magic_defence_bonus': worn.defence.magic,
        'attack_ticks': worn.attack_ticks,
    }.items():
        _merged4[_k] = _v
    return Record(_merged4)

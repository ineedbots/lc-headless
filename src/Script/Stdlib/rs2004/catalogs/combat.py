"""Food, eating, boost potions, gear lists and what a fight keeps in the backpack. Ported from rs2b0t's
api/combat/food.ts, eatTiming.ts, boostPotions.ts, keepList.ts, fightUpkeep.ts, equipment.ts, meleeWeapons.ts, ranged.ts
and rangedSettings.ts (MIT, see thirdparty/rs2b0t)."""

import _core
from rs2004 import execution
from rs2004.catalogs import _data
from rs2004.settings import SettingDef

FOOD_OPTIONS = [
    'Manta ray', 'Sea turtle', 'Shark', 'Cod', 'Mackerel', 'Curry', 'Lobster', 'Swordfish', 'Tuna', 'Salmon', 'Trout', 'Pike', 'Bass', 'Herring', 'Sardine', 'Anchovies', 'Shrimps',
    'Cooked meat', 'Cooked chicken', 'Bread', 'Stew',
    'Cake', 'Chocolate cake', 'Plain pizza', 'Meat pizza', 'Anchovy pizza', 'Pineapple pizza', 'Redberry pie', 'Meat pie', 'Apple pie',
]

# A food's partly eaten forms.
FOOD_FORMS = {
    'cake': ['cake', '2/3 cake', 'slice of cake'],
    'chocolate cake': ['chocolate cake', '2/3 chocolate cake', 'chocolate slice'],
    'plain pizza': ['plain pizza', '1/2 plain pizza'],
    'meat pizza': ['meat pizza', '1/2 meat pizza'],
    'anchovy pizza': ['anchovy pizza', '1/2 anchovy pizza'],
    'pineapple pizza': ['pineapple pizza', '1/2 pineapple pizza'],
    'redberry pie': ['redberry pie', 'half a redberry pie'],
    'meat pie': ['meat pie', 'half a meat pie'],
    'apple pie': ['apple pie', 'half an apple pie'],
}

# Hitpoints one bite heals.
FOOD_HEAL = {
    'shrimps': 3, 'shrimp': 3, 'anchovies': 3, 'sardine': 4, 'herring': 5, 'trout': 7, 'pike': 8, 'salmon': 9,
    'tuna': 10, 'lobster': 12, 'bass': 13, 'swordfish': 14, 'cod': 7, 'mackerel': 6, 'curry': 19,
    'shark': 20, 'sea turtle': 21, 'manta ray': 22,
    'cooked meat': 3, 'cooked chicken': 3, 'bread': 4, 'stew': 9,
    'cake': 4, '2/3 cake': 4, 'slice of cake': 4,
    'chocolate cake': 5, '2/3 chocolate cake': 5, 'chocolate slice': 5,
    'plain pizza': 5, '1/2 plain pizza': 5, 'meat pizza': 7, '1/2 meat pizza': 7,
    'anchovy pizza': 8, '1/2 anchovy pizza': 8, 'pineapple pizza': 10, '1/2 pineapple pizza': 10,
    'redberry pie': 3, 'half a redberry pie': 3, 'meat pie': 4, 'half a meat pie': 4,
    'apple pie': 5, 'half an apple pie': 5,
}

# Always eat at or below this, while food remains.
MIN_EAT_HP = 5
DEFAULT_FOOD_HEAL = 8
URGENT_HP_FRACTION = 0.35


def food_forms(food_name):
    key = food_name.lower()
    return FOOD_FORMS.get(key, [key])


def is_food_item(name, food_name):
    forms = food_forms(food_name) if isinstance(food_name, str) else food_name
    return (name or '').lower() in forms


def is_edible_food(item, food_name):
    """An unnoted item of the food, in any of its forms."""
    return not getattr(item, 'noted', False) and is_food_item(item.name, food_name)


def food_count(items, food_name):
    return len([i for i in items if is_edible_food(i, food_name)])


def food_heal_amount(food_name):
    """Hitpoints one bite of the food heals; 8 for a food it doesn't know."""
    key = food_name.strip().lower()
    if not key:
        return DEFAULT_FOOD_HEAL
    if key in FOOD_HEAL:
        return FOOD_HEAL[key]
    for parent, forms in FOOD_FORMS.items():
        if parent == key or key in forms:
            return FOOD_HEAL.get(parent, FOOD_HEAL.get(forms[0], DEFAULT_FOOD_HEAL))
    for name, heal in FOOD_HEAL.items():
        if name in key or key in name:
            return heal
    return DEFAULT_FOOD_HEAL


def eat_at_hp_threshold(max_hp, heal, min_hp=5):
    """The hitpoints at or below which a bite heals in full, never above max_hp - 1 nor below min_hp."""
    if max_hp <= 0:
        return min_hp
    return max(min_hp, min(max_hp - 1, max_hp - max(0, heal)))


def should_eat_to_use_food(hp, max_hp, heal, count, min_hp=5):
    """Eat when a bite heals in full, or at the floor so you don't die with food left."""
    if count <= 0 or hp <= 0 or max_hp <= 0:
        return False
    if hp <= min_hp:
        return True
    heal = max(0, heal)
    return heal > 0 and max_hp - hp >= heal


def should_eat_food(food_name, hp, max_hp, count, min_hp=5):
    return should_eat_to_use_food(hp, max_hp, food_heal_amount(food_name), count, min_hp)


def should_hold_eat(attacked_this_tick, hp_fraction, urgent_at=0.35):
    """Whether to put eating off a tick: on the tick an attack started, unless health is urgent. Eating takes
    the tick, so on the swing's tick it costs the attack, and anywhere in the cooldown it costs nothing."""
    if hp_fraction <= urgent_at:
        return False
    return attacked_this_tick


class AttackClock:
    """The tick your attack animation started on, from the animation each tick."""

    def __init__(self):
        self.reset()

    def observe(self, animation, tick):
        if animation != self.last_animation:
            self.last_animation = animation
            if animation != -1:
                self.started_tick = tick

    def attacked_this_tick(self, tick):
        return self.started_tick == tick

    def reset(self):
        self.last_animation = -1
        self.started_tick = -1


_clock = AttackClock()


def swing_started_this_tick():
    """Whether your swing began this tick, when anything that takes a tick should wait."""
    tick = _core.tick()
    _clock.observe(_core.get_local_player().animation, tick)
    return _clock.attacked_this_tick(tick)


def bury_one_in_fight(bone_name):
    """Buries one bone in a fight's cooldown, not on a swing's tick. Use with yield from; True once it's gone."""
    from rs2004.items import inventory
    if swing_started_this_tick():
        return False
    bones = inventory.first(bone_name)
    if bones is None:
        return False
    before = inventory.used()
    if not bones.interact('Bury'):
        return False
    buried = yield from execution.delay_until_ticks(lambda: inventory.used() < before, 3)
    return buried


class BoostPotion:
    """skill, short (a label), flask (the dose drawn when the loadout names none) and doses (every form)."""

    def __init__(self, skill, short, label):
        self.skill = skill
        self.short = short
        self.flask = f'{label}(3)'
        self.doses = [f'{label}({d})' for d in [4, 3, 2, 1]]

    def __repr__(self):
        return f'BoostPotion({repr(self.flask)})'


SUPER_ATTACK = BoostPotion('attack', 'Att', 'Super attack')
SUPER_STRENGTH = BoostPotion('strength', 'Str', 'Super strength')
SUPER_DEFENCE = BoostPotion('defence', 'Def', 'Super defence')
SUPER_SET = [SUPER_ATTACK, SUPER_STRENGTH, SUPER_DEFENCE]
RANGING_POTION = BoostPotion('ranged', 'Rng', 'Ranging potion')
# Checked in this order, one sip a tick: attack wins a tick both could use.
BOOST_POTIONS = [SUPER_ATTACK, SUPER_STRENGTH]
EMPTY_VIAL = 'Vial'
BOOST_FLOOR = 0.1


def boost_faded(base, effective, floor=0.1):
    """Whether a boost has worn down to within the floor of the base level. A drained level isn't one: a super
    potion restores none of it."""
    boost = effective - base
    return base > 0 and boost >= 0 and boost <= floor * base


class PotionPlan:
    def __init__(self, potion, flask, want):
        self.potion = potion
        self.flask = flask
        self.want = want

    def __repr__(self):
        return f'PotionPlan({repr(self.flask)}, {self.want})'


def _plan_for(potion, carry):
    for entry in carry:
        wanted = entry.item.strip().lower()
        for dose in potion.doses:
            if dose.lower() == wanted:
                return PotionPlan(potion, dose, entry.qty)
    return PotionPlan(potion, potion.flask, 1)


def ranging_plan(carry):
    return _plan_for(RANGING_POTION, carry)


def planned_potions(carry, potions=None):
    """The dose form and count of each potion the loadout's carry list names, else one three-dose flask."""
    return [_plan_for(p, carry) for p in (potions if potions is not None else BOOST_POTIONS)]


def potion_to_sip(plans, held, levels):
    """The one potion to drink this tick, or None: held(plan) counts flasks, levels(skill) gives (base,
    effective)."""
    for plan in plans:
        base, effective = levels(plan.potion.skill)
        if held(plan) > 0 and boost_faded(base, effective):
            return plan
    return None


SPELL_DB = _data.SPELL_DB
STAFF_RUNES = _data.STAFF_RUNES


def _spell_row(spell_name):
    wanted = spell_name.strip().lower()
    for name, row in SPELL_DB.items():
        if name.lower() == wanted:
            return row
    return None


def _provided_runes(wielded):
    provided = []
    for item in wielded:
        for staff, runes in STAFF_RUNES.items():
            if staff.lower() == item.lower():
                provided.extend([r.lower() for r in runes])
    return provided


def runes_per_cast(spell_name, wielded):
    """[{'rune': name, 'count': n}] one cast takes, less the runes a wielded staff gives, or None for a spell
    rs2b0t's table lacks."""
    row = _spell_row(spell_name)
    if row is None:
        return None
    provided = _provided_runes(wielded)
    return [{'rune': r['rune'], 'count': r['count']} for r in row['runes'] if r['rune'].lower() not in provided]


def casts_available(spell_name, wielded, held):
    """How many casts held(rune) pays for; float('inf') when a staff gives every rune, 0 for an unknown spell."""
    costs = runes_per_cast(spell_name, wielded)
    if costs is None:
        return 0
    if len(costs) == 0:
        return float('inf')
    return min([held(c['rune']) // c['count'] for c in costs])


def rune_withdraw_list(spell_name, wielded, casts):
    """The runes to withdraw for that many casts, as [{'rune', 'count'}]."""
    return [{'rune': c['rune'], 'count': c['count'] * casts} for c in (runes_per_cast(spell_name, wielded) or [])]


def spell_button_com(spell_name):
    """The staff spell chooser's button for an autocast spell, while the chooser is open, or -1. rs2b0t numbers
    it from the 289 interface; here it's found as autocast.arm finds it."""
    from rs2004.tabs import AUTOCAST_SPELLS, COMBAT_TAB, _components
    wanted = spell_name.strip().lower()
    if wanted not in AUTOCAST_SPELLS:
        return -1
    choices = [c for c in _components(COMBAT_TAB) if c.button == 'ok']
    index = AUTOCAST_SPELLS.index(wanted)
    return choices[index].id if index < len(choices) else -1


def combat_keep_names(food, style, spell=None, ammo=None, weapon=None, extra=None):
    """What a fight's deposit keeps: the food in every form, the spell's runes, the ammo and the weapon."""
    keep = food_forms(food) + list(extra or [])
    if style == 'mage' and spell is not None and spell in SPELL_DB:
        keep.extend([r['rune'] for r in SPELL_DB[spell]['runes']])
    if style == 'range' and ammo:
        keep.append(ammo)
    if weapon:
        keep.append(weapon)
    return keep


# Gear lists, the melee weapon pick and the ranged loadout: rs2b0t's api/combat/equipment.ts, meleeWeapons.ts,
# ranged.ts and rangedSettings.ts.

BOWS = [
    'Shortbow', 'Longbow',
    'Oak shortbow', 'Oak longbow',
    'Willow shortbow', 'Willow longbow',
    'Maple shortbow', 'Maple longbow',
    'Yew shortbow', 'Yew longbow',
    'Magic shortbow', 'Magic longbow',
]

CROSSBOWS = [
    'Crossbow',
    'Bronze crossbow', 'Iron crossbow', 'Steel crossbow', 'Black crossbow',
    'Mithril crossbow', 'Adamant crossbow', 'Rune crossbow',
    'Dorgeshuun crossbow', "Karil's crossbow",
]

DARTS = ['Bronze dart', 'Iron dart', 'Steel dart', 'Black dart', 'Mithril dart', 'Adamant dart', 'Rune dart']

# Arrow tiers for the bows, and bolt tiers for the crossbows.
ARROWS = ['Bronze arrow', 'Iron arrow', 'Steel arrow', 'Mithril arrow', 'Adamant arrow', 'Rune arrow', 'Dragon arrow']
BOLTS = ['Bronze bolts', 'Iron bolts', 'Steel bolts', 'Black bolts', 'Mithril bolts', 'Adamant bolts', 'Rune bolts', 'Broad bolts', 'Bone bolts']

# One-handed melee weapons, so the shield slot stays free.
# Why: the attack style comes from the labels the client offers for whatever is wielded ("aggressive" is strength),
# so a dagger's Stab/Lunge and a longsword's Chop/Slash resolve with no per-weapon mapping here.
MELEE_WEAPONS = [
    'Bronze scimitar', 'Iron scimitar', 'Steel scimitar', 'Black scimitar', 'Mithril scimitar', 'Adamant scimitar', 'Rune scimitar',
    'Bronze sword', 'Iron sword', 'Steel sword', 'Black sword', 'Mithril sword', 'Adamant sword', 'Rune sword',
    'Bronze longsword', 'Iron longsword', 'Steel longsword', 'Black longsword', 'Mithril longsword', 'Adamant longsword', 'Rune longsword',
    'Dragon longsword',
    'Bronze dagger', 'Iron dagger', 'Steel dagger', 'Black dagger', 'Mithril dagger', 'Adamant dagger', 'Rune dagger', 'Dragon dagger',
    'Dragon dagger(p)',
    'Dragon battleaxe', 'Dragon mace',
]

STAFFS = [
    'Staff', 'Magic staff',
    'Staff of air', 'Staff of water', 'Staff of earth', 'Staff of fire',
    'Battlestaff', 'Air battlestaff', 'Water battlestaff', 'Earth battlestaff', 'Fire battlestaff',
    'Mystic air staff', 'Mystic water staff', 'Mystic earth staff', 'Mystic fire staff',
]

_TIER_ATTACK = {'bronze': 1, 'iron': 1, 'steel': 5, 'black': 10, 'mithril': 20, 'adamant': 30, 'rune': 40, 'dragon': 60}
_TIER_RANK = ['bronze', 'iron', 'steel', 'black', 'mithril', 'adamant', 'rune', 'dragon']
# Why: the pack's own rolls put the longsword's stab first against stab defence 50, the metal dragons' soft side,
# while a scimitar's four-tick slash is the pick everywhere else.
_STAB_ORDER = ['longsword', 'battleaxe', 'dagger', 'sword', 'scimitar', 'mace']
_SLASH_ORDER = ['scimitar', 'sword', 'longsword', 'dagger', 'battleaxe', 'mace']


def _tier_of(name):
    return name.split(' ')[0].lower()


def _type_of(name):
    kind = ' '.join(name.split(' ')[1:]).lower()
    return kind[:-3] if kind.endswith('(p)') else kind


def _order_index(order, kind):
    return order.index(kind) if kind in order else -1


def best_melee_weapon(available, attack, prefer_stab, unusable=None):
    """The best melee weapon among available that an Attack level can wield, or None: the highest tier, then
    stab weapons first for a target soft to stab, scimitars first otherwise. unusable names those a wield
    already refused."""
    order = _STAB_ORDER if prefer_stab else _SLASH_ORDER
    have = set([n.lower() for n in available])
    refused = unusable if unusable is not None else set()
    usable = [name for name in MELEE_WEAPONS if name.lower() in have and name not in refused
              and _TIER_ATTACK.get(_tier_of(name), 1) <= attack]
    usable.sort(key=lambda name: (-_TIER_RANK.index(_tier_of(name)), _order_index(order, _type_of(name))))
    return usable[0] if usable else None


def known_melee_weapon(names):
    """The melee weapon among names that the list knows, or None."""
    have = set([n.lower() for n in names])
    for name in MELEE_WEAPONS:
        if name.lower() in have:
            return name
    return None


# Bows and darts, shared by RockCrab, MossGiant and any ranged fighter.
RANGED_WEAPONS = BOWS + DARTS
ROCK_CRAB_RANGED_WEAPONS = RANGED_WEAPONS


class RangeLoadout:
    def __init__(self, weapon, projectile, thrown):
        self.weapon = weapon
        self.projectile = projectile
        self.thrown = thrown

    def __repr__(self):
        return f'RangeLoadout({repr(self.weapon)}, {repr(self.projectile)}, {self.thrown})'


def range_loadout_of(weapon, ammo):
    """When weapon is a dart it's both the wielded weapon and the projectile stack; a bow uses the ammo
    setting."""
    wanted = weapon.strip().lower()
    dart = None
    for name in DARTS:
        if name.lower() == wanted:
            dart = name
    thrown = dart is not None or (len(wanted) > 0 and wanted == ammo.strip().lower())
    return RangeLoadout(dart if dart is not None else weapon, dart if dart is not None else ammo, thrown)


def rock_crab_range_loadout(weapon, ammo):
    return range_loadout_of(weapon, ammo)


def range_supply_empty(equipped, carried, ground):
    return equipped <= 0 and carried <= 0 and ground <= 0


CUSTOM_RANGED_SETTINGS = {
    'custom_bow': SettingDef('string', '', 'Custom ranged weapon', group='Combat', show_if={'key': 'bow', 'any_of': ['Other']},
                             help='exact item name; for thrown weapons use the same name for ammo'),
    'custom_ammo': SettingDef('string', '', 'Custom ammunition', group='Combat', show_if={'key': 'ammo', 'any_of': ['Other']},
                              help='exact item name, such as Bolts or Rune knife'),
}


def ranged_item(settings, key, fallback):
    """The bow or ammo setting's item, or its custom name when it's 'Other'. key is 'bow' or 'ammo'."""
    selected = settings.str(key, fallback).strip()
    if selected != 'Other':
        return selected
    item = settings.str('custom_bow' if key == 'bow' else 'custom_ammo', '').strip()
    if not item:
        raise ValueError(f"Enter a custom {'ranged weapon' if key == 'bow' else 'ammunition'} name")
    return item

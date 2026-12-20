"""Ported from rs2b0t's src/bot/scripts/AccountLeveler/dragons.ts (MIT, see thirdparty/rs2b0t)."""
from rs2004.catalogs._drops import DROP_DB
from bots.account_leveler.loot import SECONDARY_LOOT
from rs2004.geometry import Tile


import math
from bots.account_leveler.record import Record

__all__ = ['DRAGON_CAMPS', 'dragon_ready', 'dragon_food_levels', 'dragon_planks', 'next_dragon_quest', 'dragon_supply_levels', 'dragon_prayer']

from rs2004.quests.defs.dragonslayer.journal import DRAGON_STAGE
from rs2004.quests.data import QUESTS
from bots.account_leveler.equipment import melee_equipment
from bots.account_leveler.types import stock_of
QUEST_ORDER = [
    'runemysteries',
    'cook',
    'doric',
    'sheep',
    'priest',
    'haunted',
    'hetty',
    'romeojuliet',
    'prince',
    'hunt',
    'gobdip',
    'blackknight',
    'vampire',
    'squire',
    'arthur',
]
DRAGON_CAMPS = ['prayer-green-dragons', 'prayer-blue-dragons', 'prayer-red-dragons']
ADULT_DRAGONS = [Record({'id': 'prayer-red-dragons', 'target': 'Red dragon', 'hide': 1749, 'supply_tier': 3}),
                Record({'id': 'prayer-blue-dragons', 'target': 'Blue dragon', 'hide': 1751, 'supply_tier': 2}),
                Record({'id': 'prayer-green-dragons', 'target': 'Green dragon', 'hide': 1753, 'supply_tier': -1})]


def dragon_ready(s, minimum=40):
    return all([s.levels.get(skill) >= minimum for skill in ['attack', 'strength', 'defence', 'hitpoints']])


def dragon_food_levels(s):
    return (Record({}) if stock_of(s, 'Lobster') >= 40 or stock_of(s, 'Shark') >= 40 else Record({'fishing': 40, 'cooking': 40}))


def dragon_planks(s):
    if ((s.dragon_stage if s.dragon_stage is not None else 0)) >= DRAGON_STAGE.REPAIRED_SHIP:
        return 0
    return (min(3, stock_of(s, 'Plank')) if s.dragon_stage == DRAGON_STAGE.BOUGHT_SHIP and stock_of(s, 'Plank') > 0 else 3)


def next_dragon_quest(s, memory):
    if s.quests.get('Dragon Slayer') or not dragon_ready(s) or not s.wilderness and stock_of(s, 'Plank') < dragon_planks(s):
        return None
    points = (s.quest_points if s.quest_points is not None else sum([((q.quest_points if s.quests.get(q.name) else 0)) for q in QUESTS]))
    _v3 = ([q for q in [([q for q in QUESTS if q.id == id] or [None])[0] for id in ((['dragon'] if points >= 32 else QUEST_ORDER))] if not s.quests.get(q.name) and ((q.requirements.min_quest_points if q.requirements.min_quest_points is not None else 0)) <= points and all([s.quests.get(name) for name in ((q.requirements.quests if q.requirements.quests is not None else []))]) and not any([id.startswith(f'quest-{q.id}-') and until > s.now for id, until in list(memory.cooldowns.items())]) and ((memory.cooldowns.get(f'quest-{q.id}') if memory.cooldowns.get(f'quest-{q.id}') is not None else 0)) <= s.now] or [None])[0]
    return (_v3 if _v3 is not None else None)


def dragon_supply_levels(s):
    if ((s.dragon_stage if s.dragon_stage is not None else 0)) >= DRAGON_STAGE.REPAIRED_SHIP:
        return Record({})
    _merged4 = {}
    for _k, _v in (((Record({'smithing': 34, 'mining': 30}) if stock_of(s, 'Nails') < dragon_planks(s) * 4 else Record({})))._fields if isinstance(((Record({'smithing': 34, 'mining': 30}) if stock_of(s, 'Nails') < dragon_planks(s) * 4 else Record({}))), Record) else ((Record({'smithing': 34, 'mining': 30}) if stock_of(s, 'Nails') < dragon_planks(s) * 4 else Record({})))).items():
        _merged4[_k] = _v
    for _k, _v in (((Record({'crafting': 8}) if stock_of(s, 'Unfired bowl') < 1 else Record({})))._fields if isinstance(((Record({'crafting': 8}) if stock_of(s, 'Unfired bowl') < 1 else Record({}))), Record) else ((Record({'crafting': 8}) if stock_of(s, 'Unfired bowl') < 1 else Record({})))).items():
        _merged4[_k] = _v
    return Record(_merged4)


def dragon_prayer(s, memory, random, purpose='prayer', camp_id=None):
    from bots.account_leveler.crowding import spot_crowded
    from bots.greendragon.armour import armour_groups
    from rs2004.tabs import dragon_melee_style
    if not dragon_ready(s) or stock_of(s, 'Dragonfire shield') < 1:
        return None
    stands = [Tile(3096, 3814, 0), Tile(2897, 9799, 0), Tile(3216, 3820, 0)]
    red_armour = []
    for group in armour_groups(s.levels.get('defence'), bool(s.quests.get('Dragon Slayer'))):
        owned = ([piece for piece in group.candidates if stock_of(s, piece.name) > 0] or [None])[0]
        if owned:
            red_armour.append(Record({'item': owned.name, 'id': owned.id, 'count': 1, 'carry': 1, 'equip': True}))
    candidates = []
    for index, candidate in enumerate(DRAGON_CAMPS):
        if camp_id and candidate != camp_id:
            continue
        if index != 1 and not s.wilderness:
            continue
        if index == 2 and (not dragon_ready(s, 70) or len(red_armour) != 3):
            continue
        if memory.cooldowns.get(candidate, 0) > s.now or spot_crowded(stands[index], memory, s.now):
            continue
        candidates.append(candidate)
    fresh = [candidate for candidate in candidates if candidate not in memory.recent[-3:]]
    choices = fresh or candidates
    if not choices:
        return None
    chosen = choices[min(len(choices) - 1, math.floor(max(0, random()) * len(choices)))]
    green = chosen == DRAGON_CAMPS[0]
    red = chosen == DRAGON_CAMPS[2]
    wild = green or red
    target = 'Red dragon' if red else ('Green dragon' if green else 'Blue dragon')
    gear = melee_equipment(s, False)
    if red:
        gear = [gear[0]] + red_armour
    weapon = gear[0].item
    food = 'Shark' if stock_of(s, 'Shark') >= 40 else 'Lobster'
    food_withdraw = min(20, 28 - len(gear) - 2)
    settings = {
        'combat_style': 'melee',
        'melee_style': dragon_melee_style('strength', weapon, [target]),
        'weapon': weapon,
        'loadout': '',
        'food': food,
        'food_withdraw': food_withdraw,
        'use_potions': False,
        'use_special': True,
        'bury_bones': purpose == 'prayer',
        'solve_clues': False,
        'bank_common_junk': False,
        'loot': ['Dragon bones', 'Dragonhide'] + [item for item in DROP_DB[target] if item in SECONDARY_LOOT],
    }
    if wild:
        settings['escape'] = 'Flee to bank'
        settings['target'] = target
    else:
        settings['site'] = 'taverley-blue'
        settings['leave_via'] = 'walk'
    return Record({
        'id': chosen,
        'objective': 'prayer' if purpose == 'prayer' else 'economy',
        'label': target + ('s for Prayer' if purpose == 'prayer' else ' hides and bones'),
        'script': 'GreenDragon' if wild else 'JiveDragons',
        'combat': True,
        'wilderness': wild,
        'food': food,
        'travel': Tile(2616, 3332, 0) if red else (Tile(3094, 3493, 0) if green else Tile(2946, 3368, 0)),
        'needs': list(gear) + [Record({'item': 'Dragonfire shield', 'count': 1, 'carry': 1, 'equip': True}), Record({'item': food, 'count': 40, 'carry': food_withdraw}), Record({'item': 'Coins', 'count': 200, 'carry': 200})],
        'settings': Record(settings),
    })

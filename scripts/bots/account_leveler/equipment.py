"""Ported from rs2b0t's src/bot/scripts/AccountLeveler/equipment.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs import AXES, PICKAXES, item_db
from bots.account_leveler.record import Record

__all__ = ['gathering_tool', 'melee_equipment', 'ranged_bow']

from bots.account_leveler.offers import purchase_budget, supply_offer
from bots.account_leveler.types import requirement_key
DRAGON_WEAPONS = ['Dragon longsword', 'Dragon dagger']
_OBJECTS = {row.get('id'): row.get('obj') for row in item_db()}

metals = [
    Record({'item': 'Rune', 'level': 40}),
    Record({'item': 'Adamant', 'level': 30}),
    Record({'item': 'Mithril', 'level': 20}),
    Record({'item': 'Black', 'level': 10}),
    Record({'item': 'Steel', 'level': 5}),
    Record({'item': 'Iron', 'level': 1}),
    Record({'item': 'Bronze', 'level': 1}),
]
bows = [
    Record({'item': 'Magic shortbow', 'id': 861, 'level': 50}),
    Record({'item': 'Magic longbow', 'id': 859, 'level': 50}),
    Record({'item': 'Yew shortbow', 'id': 857, 'level': 40}),
    Record({'item': 'Yew longbow', 'id': 855, 'level': 40}),
    Record({'item': 'Maple shortbow', 'id': 853, 'level': 30}),
    Record({'item': 'Maple longbow', 'id': 851, 'level': 30}),
    Record({'item': 'Willow shortbow', 'id': 849, 'level': 20}),
    Record({'item': 'Willow longbow', 'id': 847, 'level': 20}),
    Record({'item': 'Oak shortbow', 'id': 843, 'level': 5}),
    Record({'item': 'Oak longbow', 'id': 845, 'level': 5}),
    Record({'item': 'Shortbow', 'id': 841, 'level': 1}),
    Record({'item': 'Longbow', 'id': 839, 'level': 1}),
]


def cost(s, level, choice):
    if level < choice.level or (choice.quest and not s.quests.get(choice.quest)):
        return float('inf')
    _merged1 = {}
    for _k, _v in (choice._fields if isinstance(choice, Record) else choice).items():
        _merged1[_k] = _v
    for _k, _v in {'count': 1}.items():
        _merged1[_k] = _v
    key = requirement_key(Record(_merged1)).lower()
    _v2 = s.stock.get(key)
    if ((_v2 if _v2 is not None else 0)) > 0:
        return 0
    if (any([item.lower() == key or item.lower() == choice.item.lower() for item in s.unavailable_items]) if s.unavailable_items is not None else None):
        return float('inf')
    offer = supply_offer(choice.item)
    if offer and choice.id is not None and offer.item.obj != _OBJECTS.get(choice.id):
        return float('inf')
    if offer and offer.keeper in ['Scavvo', 'Oziach'] and not s.quests.get('Dragon Slayer'):
        return float('inf')
    return (purchase_budget(offer, 1) if offer else float('inf'))


def choose(s, level, choices, fallback, coins):
    def _fn4(choice):
        price = cost(s, level, choice)
        return price == 0 or price <= coins - 200
    _v5 = ([_x for _x in choices if _fn4(_x)] or [None])[0]
    selected = (_v5 if _v5 is not None else fallback)
    _merged6 = {}
    for _k, _v in {'item': selected.item}.items():
        _merged6[_k] = _v
    for _k, _v in (((Record({}) if selected.id is None else Record({'id': selected.id})))._fields if isinstance(((Record({}) if selected.id is None else Record({'id': selected.id}))), Record) else ((Record({}) if selected.id is None else Record({'id': selected.id})))).items():
        _merged6[_k] = _v
    for _k, _v in {'count': 1, 'carry': 1}.items():
        _merged6[_k] = _v
    return Record(_merged6)


def gathering_tool(s, kind):
    if kind == 'axe' and s.levels.get('woodcutting') >= 41 and s.stock.get('rune axe', 0) == 0 and s.market_item is not None:
        need = Record({'item': 'Rune axe', 'count': 1, 'carry': 1})
        if s.market_item(need) is not None:
            return need
    tiers = [(Record({'item': tier.name, 'level': tier.level})) for tier in ((AXES if kind == 'axe' else PICKAXES))]
    _v7 = s.stock.get('coins')
    return choose(s, s.levels.get(('woodcutting' if kind == 'axe' else 'mining')), tiers, tiers[len(tiers) - 1], (_v7 if _v7 is not None else 0))


def choices_for(suffixes):
    choices = []
    for metal in metals:
        for suffix in suffixes:
            if suffix in ['longsword', 'sword', 'mace'] and metal.item != 'Rune':
                continue
            choice = Record({'item': f'{metal.item} {suffix}', 'level': metal.level})
            if metal.item == 'Rune' and suffix == 'platebody':
                choice.quest = 'Dragon Slayer'
            choices.append(choice)
    return choices


def melee_equipment(s, rune_alternatives=True):
    coins = s.stock.get('coins', 0)
    dragons = [Record({'item': item, 'level': 60, 'quest': 'Lost City'}) for item in DRAGON_WEAPONS if s.stock.get(item.lower(), 0) > 0]
    slots = [
        Record({'level': s.levels.get('attack'), 'choices': dragons + choices_for(['scimitar', 'longsword', 'sword', 'mace'] if rune_alternatives else ['scimitar']), 'fallback': Record({'item': 'Iron scimitar', 'level': 1})}),
        Record({'level': s.levels.get('defence'), 'choices': choices_for(['platebody', 'chainbody']), 'fallback': Record({'item': 'Iron chainbody', 'level': 1})}),
        Record({'level': s.levels.get('defence'), 'choices': choices_for(['platelegs', 'plateskirt']), 'fallback': Record({'item': 'Iron platelegs', 'level': 1})}),
    ]
    kit = []
    for index, slot in enumerate(slots):
        remaining = 0
        for next_slot in slots[index + 1:]:
            minimum = min([cost(s, next_slot.level, choice) for choice in next_slot.choices])
            if minimum != float('inf'):
                remaining += minimum
        need = choose(s, slot.level, slot.choices, slot.fallback, coins - remaining)
        if s.stock.get(requirement_key(need).lower(), 0) <= 0:
            offer = supply_offer(need.item)
            if offer:
                coins -= purchase_budget(offer, 1)
        need['equip'] = True
        kit.append(need)
    for choice in choices_for(['full helm', 'med helm']):
        price = cost(s, s.levels.get('defence'), choice)
        if price == 0 or price <= coins - 200:
            kit.append(Record({'item': choice.item, 'count': 1, 'carry': 1, 'equip': True}))
            break
    if s.quests.get('Family Crest') and s.stock.get('chaos gauntlets', 0) > 0:
        kit.append(Record({'item': 'Chaos gauntlets', 'count': 1, 'carry': 1, 'equip': True}))
    return kit


def ranged_bow(s):
    if s.market_item is not None:
        for bow in bows:
            if bow.level > s.levels.get('ranged'):
                continue
            price = cost(s, s.levels.get('ranged'), bow)
            need = Record({'item': bow.item, 'id': bow.id, 'count': 1, 'carry': 1, 'equip': True})
            if price == 0 or price <= s.stock.get('coins', 0) - 200:
                return need
            if price == float('inf') and bow.item.lower().endswith('shortbow') and s.stock.get('coins', 0) > 200 and s.market_item(need) is not None:
                return need
    need = choose(s, s.levels.get('ranged'), bows, Record({'item': 'Shortbow', 'id': 841, 'level': 1}), s.stock.get('coins', 0))
    need['equip'] = True
    return need


def ranged_armour(s):
    from bots.account_leveler.types import stock_of
    tiers = [(70, [2503, 2497, 2491]), (60, [2501, 2495, 2489]), (50, [2499, 2493, 2487]), (40, [1135, 1099, 1065])]
    from rs2004.catalogs import item_db
    rows = {row.get('id'): row for row in item_db()}
    kit = []
    remaining = stock_of(s, 'Coins') - 200
    for slot in range(3):
        if slot == 2 and s.quests.get('Family Crest') and stock_of(s, 'Chaos gauntlets') > 0:
            kit.append(Record({'item': 'Chaos gauntlets', 'count': 1, 'carry': 1, 'equip': True}))
            continue
        for level, ids in tiers:
            if s.levels.get('ranged') < level or slot == 0 and (s.levels.get('defence') < 40 or level == 40 and not s.quests.get('Dragon Slayer')):
                continue
            row = rows.get(ids[slot])
            if row is None:
                continue
            choice = Record({'item': row.get('name'), 'id': ids[slot], 'level': level})
            price = cost(s, s.levels.get('ranged'), choice)
            need = Record({'item': choice.item, 'id': choice.id, 'count': 1, 'carry': 1, 'equip': True})
            market = s.market_item is not None and s.market_item(need) is not None
            if price == 0 or price <= remaining or market and remaining > 0:
                kit.append(need)
                if price != float('inf'):
                    remaining -= price
                break
    return kit

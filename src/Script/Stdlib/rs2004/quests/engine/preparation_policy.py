"""Ported from rs2b0t's src/bot/api/ai/quests/engine/preparationPolicy.ts (MIT, see thirdparty/rs2b0t)."""

import math
from rs2004.quests.defs.deathplateau.journal import DP_FLAG
from rs2004.quests.defs.ikov.areas import IKOV_BOWS, IKOV_OBJ
from rs2004.quests.defs.ikov.journal import IKOV_STAGE
from rs2004.quests.defs.upass.areas import PASS_ARROW_TARGET
from rs2004.catalogs.record import Record
from rs2004.quests.defs.tbwt.areas import FOOD_TARGET as TB_FOOD_TARGET, TB_MAIN
from rs2004.quests.defs.touristtrap_supplies import TOURIST_TRAP_FOOD_TARGET
from rs2004.quests.food import FOOD_FLOAT
from rs2004.quests.food import QUEST_RATIONS, ration_loadout
from rs2004.catalogs.combat import FOOD_OPTIONS, food_heal_amount
from rs2004.game import skills
from rs2004.quests.pickaxe import quest_pickaxes
from rs2004.quests.defs.shieldofarrav.journal import SOA_STAGE
from rs2004.quests.defs.horror.areas import HD_STAGE
from rs2004.quests.defs.horror.journal import HD_FLAG

__all__ = ['quest_food_request', 'quest_preparation_request']

from rs2004.catalogs.tables import item_db
ITEM_DB = item_db()
from rs2004.market._data import UNTRADEABLE_IDS
def supplies(*items):
    return [(Record({'item': item, 'count': 1}) if isinstance(item, str) else Record({'item': item[0], 'count': item[1]})) for item in items]


SUPPLIES = Record({
    'elemental_workshop': supplies('Hammer', 'Thread'),
    'priestperil': supplies('Bronze pickaxe'),
    'death': supplies(['Bread', 10], ['Trout', 10]),
    'itwatchtower': supplies('Guam leaf', 'Bat bones', 'Gold bar'),
    'tbwt': supplies('Small fishing net', 'Seaweed'),
    'upass': supplies(['Bronze arrow', PASS_ARROW_TARGET], 'Tinderbox', 'Spade', 'Bucket'),
    'regicide': supplies('Spade'),
    'legends': supplies('Rune axe', 'Lockpick', 'Unpowered orb', ['Cosmic rune', 3], ['Prayer potion(4)', 3]),
})
FOOD_COUNTS = Record({
    'squire': 8,
    'haunted': 8,
    'hunt': 8,
    'blackarmgang': 8,
    'gobdip': 8,
    'demon': 8,
    'blackknight': 8,
    'druid': 8,
    'zanaris': 8,
    'itwatchtower': 8,
    'junglepotion': 8,
    'tbwt': TB_FOOD_TARGET,
    'zombiequeen': 8,
    'elemental_workshop': 8,
    'troll': 8,
    'eadgar': 8,
    'biohazard': 8,
    'crest': 10,
    'horror': 8,
    'chompybird': 6,
    'upass': 8,
    'regicide': 8,
    'viking': 8,
    'hero': 8,
    'legends': 9,
})
FIXED_FOOD = Record({'upass': 'Lobster', 'regicide': 'Shark'})
FOOD_CHOICES = Record({
    'crest': ['Lobster', 'Shark', 'Trout', 'Herring'],
    'legends': ['Lobster', 'Shark', 'Swordfish', 'Tuna'],
    'ikov': ['Lobster', 'Swordfish', 'Tuna'],
    'elemental_workshop': ['Lobster', 'Swordfish', 'Salmon', 'Trout'],
})
MATERIAL_FOOD = Record({
    'death': ['bread', 'trout'],
    'crest': ['tuna', 'bass', 'salmon', 'shrimps', 'swordfish'],
    'tbwt': ['banana', 'sliced banana', 'raw karambwan', 'karambwan', 'poorly cooked karambwan'],
    'regicide': ['cooked rabbit'],
})
FISH = [['Swordfish', 50, 45], ['Bass', 46, 43], ['Tuna', 35, 30], ['Salmon', 30, 25], ['Shrimps', 1, 1]]
PROTECT = Record({'melee': 43, 'missiles': 40, 'magic': 37})
ORDINARY_SUPPLIES = set(['coins'])
for _key in SUPPLIES.keys():
    for _item in SUPPLIES.get(_key):
        ORDINARY_SUPPLIES.add(_item.item.lower())


def ordinary_item(name):
    if (name.lower() in ORDINARY_SUPPLIES):
        return True
    matches = [item for item in ITEM_DB if item.name.lower() == name.lower()]
    return len(matches) == 1 and not (matches[0].id in UNTRADEABLE_IDS)


def allowed_food(id, name):
    return name.lower() not in MATERIAL_FOOD.get(id, []) and (id != 'horror' or food_heal_amount(name) >= 12)


MIXED_FOOD_KITS = set(['upass', 'regicide', 'legends', 'ikov', 'elemental_workshop', 'crest', 'horror', 'itwatchtower'])
MATERIAL_FOOD.squire = ['redberry pie', 'half a redberry pie']
MATERIAL_FOOD.tbwt.append('cooked karambwan')


def quest_food_request(module, configured, stock=None):
    if stock is None:
        stock = {}
    id = module.record.id
    if id == 'desertrescue' and not (configured and configured.strip()):
        return None
    _v1 = FOOD_COUNTS.get(id)
    _v2 = (_v1 if _v1 is not None else module.food)
    count = (_v2 if _v2 is not None else ((FOOD_FLOAT if module.sustain else 0)))
    if id == 'desertrescue':
        count = TOURIST_TRAP_FOOD_TARGET
    if count <= 0:
        return None
    mixed = id in MIXED_FOOD_KITS
    preferred = configured.strip() if configured else None
    sustain_foods = module.sustain.foods if module.sustain else []
    candidates = QUEST_RATIONS if mixed else FOOD_OPTIONS + list(sustain_foods) + ([preferred] if preferred else [])
    allowed = [name for name in candidates if allowed_food(id, name)]
    accepted = [name for name in allowed if preferred and name.lower() == preferred.lower()]
    fallback = FIXED_FOOD.get(id) or (accepted[0] if accepted else ('Lobster' if mixed else next(iter([name for name in sustain_foods if name in allowed]), 'Trout')))
    stocked = sorted([name for name in allowed if stock.get(name.lower(), 0) > 0], key=food_heal_amount, reverse=True)
    full = [name for name in stocked if stock.get(name.lower(), 0) >= count]
    if id == 'waterfall' and not full:
        return None
    # Only cookable fish can be replenished by the preparation producer.
    cookable = set(['Shrimps', 'Sardine', 'Herring', 'Anchovies', 'Trout', 'Pike', 'Salmon', 'Tuna', 'Lobster', 'Bass', 'Swordfish', 'Shark', 'Cod', 'Mackerel'])
    partial = [name for name in stocked if name in cookable]
    item = full[0] if full else (partial[0] if partial else fallback)
    return Record({'item': item, 'count': count})


def quest_preparation_request(module, food_name, status, stock=None, stock_ids=None, progress=None):
    if stock is None:
        stock = {}
    if status == 'unknown' or status == 'complete':
        return None
    id = module.record.id
    if id == 'desertrescue' and status == 'in_progress':
        return None
    if id == 'blackarmgang' and progress is not None and progress.stage in (SOA_STAGE.PHOENIX_JOINED, SOA_STAGE.BLACKARM_JOINED):
        return None
    levels = {}

    def skill(name, level):
        _v6 = levels.get(name)
        levels[name] = max((_v6 if _v6 is not None else 0), level)

    def count(name):
        return (stock.get(name.lower()) if stock.get(name.lower()) is not None else 0)

    def has(*names):
        return any([count(name) > 0 for name in names])

    for requirement in (module.record.requirements.skills if module.record.requirements.skills is not None else []):
        skill(requirement.skill, requirement.level)
    if module.pray and id != 'troll':
        skill('prayer', PROTECT.get(module.pray.protect))
    if id == 'upass':
        skill('ranged', 25)
    items = []
    if status == 'not_started':
        required = [(Record({'item': item.name, 'count': item.qty})) for item in [item for item in module.record.items if item.kind == 'mustHave' and ordinary_item(item.name)]]
        for supply in list((SUPPLIES.get(id) if SUPPLIES.get(id) is not None else [])) + list(required):
            if id == 'tbwt' and supply.item.startswith('Agility potion'):
                continue
            if supply.item == 'Bronze pickaxe':
                mining = max(1, skills.effective('mining'))
                attack = max(1, skills.level('attack')) if id == 'desertrescue' else float('inf')
                if any([p.level <= mining and p.attack_level <= attack and
                        (stock_ids.get(p.id, 0) if stock_ids is not None else count(p.name)) > 0 for p in quest_pickaxes]):
                    continue
            if supply.item.endswith('potion(4)'):
                base = supply.item[0:-3]
                doses = sum([count(f'{base}({dose})') * dose for dose in [1, 2, 3, 4]])
                if doses >= supply.count * 4:
                    continue
            existing = ([item for item in items if item.item.lower() == supply.item.lower()] or [None])[0]
            if existing:
                existing.count = max(existing.count, supply.count)
            else:
                items.append(Record({'item': supply.item, 'count': supply.count}))
        if id == 'squire' and count('Iron bar') < 2:
            skill('smithing', 15)
            if count('Iron ore') < 2 - count('Iron bar'):
                skill('mining', 15)
        if id == 'elemental_workshop' and count('Coal') < 4:
            skill('mining', 30)
        if id == 'druidspirit' and not has('Silver sickle', 'Silver sickle(b)', 'Silver bar'):
            skill('smithing', 20)
            if not has('Silver ore'):
                skill('mining', 20)
        if id == 'chompybird':
            skill('crafting', 5)
        if id == 'tbwt':
            skill('firemaking', 30)
        if id == 'regicide' and count('Coal') < 12:
            skill('mining', 30)
        if id == 'dragon':
            if not has('Unfired bowl'):
                skill('crafting', 8)
            if count('Nails') < 12:
                skill('smithing', 34)
                bars = max(0, math.ceil((12 - count('Nails')) / 2) - count('Steel bar'))
                if count('Iron ore') < bars:
                    skill('mining', 15)
                if count('Coal') < bars * 2:
                    skill('mining', 30)
        if id == 'crest':
            for fish, fishing, cooking in FISH:
                if has(fish):
                    continue
                skill('cooking', cooking)
                if not has(f'Raw {fish}'):
                    skill('fishing', fishing)
        if id == 'hero':
            if not has('Ice gloves', 'Fire feather'):
                skill('mining', 50)
            if not has('Lava eel'):
                skill('cooking', 53)
            if not has('Lava eel', 'Raw lava eel'):
                skill('fishing', 53)
                if not has('Oily fishing rod', 'Blamish oil'):
                    skill('herblore', 25)
    if id == 'horror' and count('Nails') < 8 and (status == 'not_started' or (progress is not None and progress.stage == HD_STAGE.STARTED and HD_FLAG.BRIDGE not in progress.flags)):
        skill('smithing', 34)
    if id == 'ikov' and (status == 'not_started' or (progress is not None and progress.stage < IKOV_STAGE.KILLED_WARRIOR)):
        bow = ([bow for bow in IKOV_BOWS if (stock_ids.get(bow.id, 0) > 0 if stock_ids is not None else has(bow.name))] or [None])[0]
        if bow is not None:
            skill('ranged', bow.ranged)
        else:
            skill('fletching', 65)
            stave = stock_ids.get(IKOV_OBJ.UNSTRUNG_YEW_SHORTBOW, 0) > 0 if stock_ids is not None else has('Yew shortbow (u)')
            if not stave and not has('Yew logs'):
                skill('woodcutting', 60)
            if not has('Bow string'):
                skill('crafting', 10)
    if id == 'death' and status == 'in_progress' and progress is not None and not has('Secret way map'):
        delivered = any([flag in progress.flags for flag in [DP_FLAG.SUPPLIES, DP_FLAG.GOT_MAP, DP_FLAG.SCOUTED]])
        if not delivered:
            items.extend([Record({'item': supply.item, 'count': supply.count}) for supply in SUPPLIES.death])
    if id == 'tbwt' and not (progress is not None and 'agility' in progress.flags) and (((progress.stage if progress is not None else None) if (progress.stage if progress is not None else None) is not None else 0)) < TB_MAIN.ALL_BROTHERS:
        doses = sum([count(f'Agility potion({dose})') * dose for dose in [1, 2, 3, 4]])
        if doses < 4:
            items.append(Record({'item': 'Agility potion(3)', 'count': count('Agility potion(3)') + math.ceil((4 - doses) / 3)}))
    food = None if id in ('waterfall', 'haunted', 'prince') else quest_food_request(module, food_name, stock)
    if food and id in MIXED_FOOD_KITS and count(food.item) < food.count:
        portions = ration_loadout(food.count, lambda item: count(item.name) if allowed_food(id, item.name) else 0)
        if portions and sum([portion.qty for portion in portions]) == food.count:
            food.item = portions[0].item.name
            food.count = portions[0].qty
            items.extend([Record({'item': portion.item.name, 'count': portion.qty}) for portion in portions[1:]])
    skills = [(Record({'skill': name, 'level': level})) for name, level in list(levels.items())]
    request = Record({})
    if skills:
        request.skills = skills
    if items:
        request.items = items
    if food:
        request.food = food
    return request

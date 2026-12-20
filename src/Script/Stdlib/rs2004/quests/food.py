"""The quests' food: rs2b0t's api/ai/quests/food.ts (MIT, see thirdparty/rs2b0t). quest_food.name is the food
AIOQuester was set to."""

from rs2004.catalogs.combat import FOOD_OPTIONS, food_forms, food_heal_amount
from rs2004.catalogs.record import Record
from rs2004.catalogs.tables import item_db
from rs2004.quests.engine.types import quest_step

__all__ = ['quest_food', 'FOOD_FLOAT', 'QUEST_FOOD_ITEMS', 'QUEST_RATIONS', 'ration_loadout',
           'carried_rations', 'draw_quest_rations', 'quest_food_names', 'food_allowance']

_ration_forms = set()
for _name in FOOD_OPTIONS:
    for _form in food_forms(_name):
        _ration_forms.add(_form.replace(' ', ''))
QUEST_FOOD_ITEMS = sorted([Record({'id': item.id, 'name': item.name}) for item in item_db()
                           if item.consumable == 'eat' and item.name.lower().replace(' ', '') in _ration_forms],
                          key=lambda item: food_heal_amount(item.name), reverse=True)
QUEST_RATIONS = [item.name for item in QUEST_FOOD_ITEMS]


def ration_loadout(target, count):
    portions = []
    remaining = max(0, target)
    for item in QUEST_FOOD_ITEMS:
        qty = min(remaining, max(0, count(item)))
        if qty > 0:
            portions.append(Record({'item': item, 'qty': qty}))
        remaining -= qty
        if remaining == 0:
            break
    return portions


def carried_rations(snap):
    return sum([snap.inv_ids.get(item.id, 0) if snap.inv_ids is not None else snap.inv.get(item.name.lower(), 0)
                for item in QUEST_FOOD_ITEMS])


def draw_quest_rations(snap, target, bank):
    missing = target - carried_rations(snap)
    if missing <= 0:
        return None
    if not snap.bank_known:
        return quest_step('scan_bank', bank=bank)
    for item in QUEST_FOOD_ITEMS:
        count = snap.bank_ids.get(item.id, 0) if snap.bank_ids is not None else (snap.bank or {}).get(item.name.lower(), 0)
        qty = min(missing, count)
        if qty > 0:
            return quest_step('withdraw', items=[{'id': item.id, 'name': item.name, 'qty': qty}], bank=bank)
    return None


def food_allowance(items, limit):
    allowed = {}
    remaining = max(0, limit)
    for item in sorted(items, key=lambda item: food_heal_amount(item.name), reverse=True):
        qty = min(remaining, max(0, item.count))
        allowed[item.id] = qty
        remaining -= qty
    return allowed


class _QuestFood:
    def __init__(self):
        self.name = 'Trout'


quest_food = _QuestFood()


def quest_food_names(fallbacks, configured=None):
    if configured is None:
        configured = quest_food.name
    names = {name.strip().lower(): name.strip() for name in [configured] + list(fallbacks) if name and name.strip()}
    return sorted(list(names.values()), key=food_heal_amount, reverse=True)

# Why: 8 unless a quest proves it needs more; the old 12-to-20 packs spent most of the inventory on food that was never
# eaten.
FOOD_FLOAT = 8

"""Consume the weakest carried ration to make room, finishing partial food first."""

from rs2004 import execution
from rs2004.catalogs.combat import FOOD_OPTIONS
from rs2004.execution import event_signal
from rs2004.items import inventory
from rs2004.quests.food import QUEST_FOOD_ITEMS

SLOT_FOODS = sorted(list(reversed(QUEST_FOOD_ITEMS)), key=lambda food: 1 if food.name in FOOD_OPTIONS else 0)
EMPTY_DISHES = [2313, 1923]


def eat_for_slots(need, log, foods=None):
    choices = SLOT_FOODS if foods is None else [food for food in SLOT_FOODS if food.name in foods]
    for bite in range(84):
        if inventory.free() >= need:
            return True
        if event_signal.pending():
            return False
        pack = inventory.items()
        food = None
        for choice in choices:
            food = ([item for item in pack if item.id == choice.id] or [None])[0]
            if food is not None:
                break
        if food is None:
            log(f'{inventory.free()} free slots for {need} needed, and no food to eat for the rest')
            return False
        dishes = sum([inventory.count_by_id(id) for id in EMPTY_DISHES])
        log(f'eating {food.name} for a free slot')
        if not food.interact('Eat'):
            return False
        changed = yield from execution.delay_until(lambda: all([item.slot != food.slot or item.id != food.id for item in inventory.items()]), 3000)
        if not changed:
            return False
        if sum([inventory.count_by_id(id) for id in EMPTY_DISHES]) > dishes:
            dish = ([item for item in inventory.items() if item.id in EMPTY_DISHES] or [None])[0]
            if dish is not None:
                dish.interact('Drop')
        yield from execution.delay_ticks(3)
    return inventory.free() >= need

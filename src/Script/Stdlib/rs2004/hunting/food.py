"""Hunt food selection from rs2b0t's api/combat/hunting/food.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.combat import FOOD_OPTIONS, food_count, food_forms, food_heal_amount, is_food_item
from rs2004.catalogs.loadout import script_food
from rs2004.items import inventory
from rs2004.settings import SettingDef

BEST_FOOD = 'Best available food'
HUNT_FOOD_SETTING = SettingDef('string', 'Best available food', 'Food', options=[BEST_FOOD, ''] + FOOD_OPTIONS,
                               option_labels={'': 'Loadout or site default'}, allow_custom_option=True, group='Food & healing',
                               help='Choose the strongest stocked food that fills the trip, or the food with the most healing left.')


def hunt_food(settings, fallback, target):
    choice = settings.str('food', BEST_FOOD).strip()
    if choice != BEST_FOOD:
        return choice or script_food(settings, fallback)
    stock = {}
    for item in inventory.items() + bank.items():
        if not item.name or item.noted:
            continue
        name = item.name.lower()
        stock[name] = stock.get(name, 0) + item.count
    best = fallback
    best_score = 0
    full_trip = False
    for name in FOOD_OPTIONS:
        forms = food_forms(name)
        items = 0
        bites = 0
        for index, form in enumerate(forms):
            count = stock.get(form, 0)
            items += count
            bites += count * (len(forms) - index)
        if not items:
            continue
        full = items >= target
        score = food_heal_amount(name) * (1 if full else bites)
        if (full and not full_trip) or (full == full_trip and score > best_score):
            best = name
            best_score = score
            full_trip = full
    return best


def bank_food_form(food):
    for form in food_forms(food):
        matches = [item for item in bank.items() if item.name and item.name.lower() == form and item.count > 0]
        if matches:
            return matches[0].name
    return food


def pick_bank_food(host):
    pick = getattr(host, 'pick_food', None)
    if pick is None:
        return
    previous = host.food_name()
    pick()
    if previous != host.food_name():
        yield from bank.deposit_all_matching(lambda name, id: is_food_item(name, previous))


def withdraw_hunt_food(food, target):
    def held():
        return food_count(inventory.items(), food)
    for attempt in range(28):
        if held() >= target or inventory.is_full():
            break
        before = held()
        need = target - before
        bank.withdraw(bank_food_form(food), 'Withdraw-10' if need >= 10 else ('Withdraw-5' if need >= 5 else 'Withdraw-1'))
        changed = yield from execution.delay_until(lambda: held() > before, 2500)
        if not changed:
            break
    return held()

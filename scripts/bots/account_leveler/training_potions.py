"""Dose-aware melee potion replenishment; unfinished stock reduces herb demand."""

from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of

RECIPES = [('attack', 45, 'Irit leaf', 209, 101, 'Eye of newt', 145),
           ('strength', 55, 'Kwuarm', 213, 105, 'Limpwurt root', 157)]


def potion_doses(s, skill):
    return sum([stock_of(s, 'Super ' + skill + '(' + str(dose) + ')') * dose for dose in [1, 2, 3, 4]])


def brew(s, objective, recipe):
    skill, level, herb, unid, unfinished, secondary, output_id = recipe
    missing = max(0, (300 - potion_doses(s, skill) + 2) // 3)
    herbs = max(0, missing - stock_of(s, '#' + str(unfinished)))
    output = Record({'item': 'Super ' + skill + '(3)', 'id': output_id, 'count': stock_of(s, '#' + str(output_id)) + missing})
    needs = [Record({'item': secondary, 'count': missing})] if missing else []
    if herbs:
        needs += [Record({'item': 'Vial of water', 'count': herbs}), Record({'item': herb, 'count': herbs})]
    return Record({'id': 'stock-super-' + skill, 'label': 'Stock super ' + skill + ' potions', 'objective': objective,
                   'script': 'PotionMaker', 'settings': {'herb': herb, 'secondary': secondary, 'output_id': output_id, 'output_count': output.count},
                   'needs': needs, 'output': output})


def training_potion_plans(s, objective):
    if not s.quests.get('Druidic Ritual'):
        return []
    plans = []
    for recipe in RECIPES:
        skill, level, herb, unid, unfinished, secondary, output_id = recipe
        if s.levels.get('herblore') < level:
            continue
        plan = brew(s, objective, recipe)
        ready = min(stock_of(s, secondary), stock_of(s, '#' + str(unfinished)) + min(stock_of(s, herb) + stock_of(s, '#' + str(unid)), stock_of(s, 'Vial of water') + stock_of(s, 'Vial')))
        missing = plan.output.count - stock_of(s, '#' + str(output_id))
        if potion_doses(s, skill) < 30 or missing >= 14 and ready >= missing:
            plans.append((ready, plan))
    return [plan for ready, plan in sorted(plans, key=lambda row: -row[0])]


def refresh_potion_batch(s, plan):
    for recipe in RECIPES:
        if plan.id == 'stock-super-' + recipe[0]:
            return brew(s, plan.objective, recipe)
    return plan


def melee_boosts(s, needs):
    settings = {}
    for skill in ['attack', 'strength']:
        for dose in [4, 3, 2, 1]:
            name = 'Super ' + skill + '(' + str(dose) + ')'
            if stock_of(s, name) > 0:
                needs.append(Record({'item': name, 'count': 1, 'carry': 1}))
                settings['use_super_' + skill] = True
                break
    return settings

"""AutoFighter boost plans adapted from rs2b0t's potions.ts (MIT)."""

from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.combat import SUPER_SET, planned_potions, potion_to_sip
from rs2004.execution import event_signal
from rs2004.game import game, skills
from rs2004.items import inventory


def fighter_potion_plans(settings, style, carry):
    chosen = [p for p in SUPER_SET if settings.bool('use_super_' + p.skill, False) and (style == 'melee' or p.skill == 'defence')]
    plans = planned_potions(carry, chosen)
    for plan in plans:
        plan.want = max(0, min(27, int(settings.num('super_' + plan.potion.skill + '_count', plan.want))))
    return [p for p in plans if p.want > 0]


class FighterPotions:
    def __init__(self, plans, log):
        self.plans = plans
        self.log = log
        self.retry_at = -1
        self.busy = False
        self.warned = []

    def held(self, plan):
        return sum([i.count for i in inventory.items() if not i.noted and i.name in plan.potion.doses])

    def keep_names(self):
        names = []
        for plan in self.plans:
            names.extend(plan.potion.doses)
        return names

    def due(self):
        if self.busy or game.tick() < self.retry_at or bank.is_open() or event_signal.pending():
            return None
        return potion_to_sip(self.plans, self.held, lambda skill: (skills.level(skill), skills.effective(skill)))

    def sip(self):
        plan = self.due()
        if plan is None:
            return False
        doses = [i for i in inventory.items() if not i.noted and i.name in plan.potion.doses and 'Drink' in i.actions()]
        self.retry_at = game.tick() + 5
        if not doses:
            return False
        dose = doses[0]
        name = dose.name
        before = skills.effective(plan.potion.skill)
        count = lambda: sum([i.count for i in inventory.items() if not i.noted and i.name == name])
        bottles = count()
        self.busy = True
        try:
            result = False
            if dose.interact('Drink'):
                changed = lambda: skills.effective(plan.potion.skill) > before and count() < bottles
                yield from execution.delay_until(lambda: changed() or event_signal.pending(), 3000)
                result = changed()
        except Exception as e:
            self.busy = False
            self.retry_at = game.tick() + 5
            raise e
        self.busy = False
        self.retry_at = game.tick() + 5
        if result:
            self.log(f'Drank {name}')
        return result

    def restock(self, reserve_slots=0):
        if not self.plans or event_signal.pending():
            return
        result = yield from bank.set_note_mode(False)
        if not result:
            return
        for plan in self.plans:
            names = [plan.flask] + [n for n in plan.potion.doses if n != plan.flask]
            for name in names:
                if event_signal.pending():
                    return
                qty = min(plan.want - self.held(plan), bank.count(name), inventory.free() - max(0, reserve_slots))
                if qty <= 0:
                    continue
                before = self.held(plan)
                result = yield from bank.withdraw_x(name, qty)
                if not result:
                    break
                yield from execution.delay_until(lambda: self.held(plan) > before or event_signal.pending(), 3000)
                if self.held(plan) <= before:
                    break
            if self.held(plan) > 0:
                self.warned = [s for s in self.warned if s != plan.potion.skill]
            elif plan.potion.skill not in self.warned and all([bank.count(n) == 0 for n in plan.potion.doses]):
                self.warned.append(plan.potion.skill)
                self.log(f'No {plan.flask} in the bank; continuing unboosted')

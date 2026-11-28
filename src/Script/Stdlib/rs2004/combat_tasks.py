"""Shared combat actions adapted from rs2b0t's ArmAutocast and eating (MIT)."""

import _core
from rs2004 import execution
from rs2004.bot import Task
from rs2004.execution import event_signal
from rs2004.game import skills
from rs2004.items import equipment, inventory
from rs2004.tabs import autocast


def _set_status(bot, text):
    setter = getattr(bot, 'set_status', None)
    if callable(setter):
        setter(text)
    else:
        bot.status = text


def should_eat_now(food, count):
    from rs2004.catalogs.combat import should_eat_food
    return should_eat_food(food, skills.effective('hitpoints'), skills.level('hitpoints'), count)


def eat_selected_food(bot, food, confirm='bite'):
    if food is None or event_signal.pending():
        return False
    _set_status(bot, f'eating {food.name} ({round(skills.hp_fraction() * 100)}% hp)')
    hp = skills.effective('hitpoints')
    id = food.id
    count = inventory.count_by_id(id)
    if not food.interact('Eat'):
        return False
    if confirm == 'heal':
        result = yield from execution.delay_until(lambda: skills.effective('hitpoints') > hp, 3000)
        return result
    result = yield from execution.delay_until_ticks(lambda: inventory.count_by_id(id) < count or skills.effective('hitpoints') > hp, 2)
    return result


class ArmAutocast(Task):
    def __init__(self, bot, enabled=None, staff=None):
        Task.__init__(self, label='arm autocast')
        self.bot = bot
        self.enabled = enabled
        self.staff = staff
        self.fails = 0
        self.retry_at = 0

    def validate(self):
        if event_signal.pending() or (self.enabled is not None and not self.enabled()):
            return False
        if autocast.armed() or _core.step_time() < self.retry_at or self.bot.casts_left() < 1:
            return False
        staff = self.staff() if self.staff is not None else getattr(self.bot, 'weapon', '')
        return autocast.staff_tab_attached() or bool(staff and equipment.contains(staff)) or any(['staff' in (i.name or '').lower() for i in equipment.items()])

    def execute(self):
        if event_signal.pending():
            return
        spell = self.bot.spell
        _set_status(self.bot, f'arming autocast: {spell}')
        armed = yield from autocast.arm(spell, self.bot.log)
        if armed:
            self.fails = 0
        else:
            self.fails += 1
            if self.fails >= 5:
                self.fails = 0
                self.retry_at = _core.step_time() + 60000
                self.bot.log(f"WARNING: could not arm autocast for '{spell}' — retrying in 60s")

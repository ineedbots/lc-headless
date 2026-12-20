"""Quest prayer decanting from rs2b0t 8210032 (MIT)."""

import math
from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of
from rs2004.quests.prayer import PRAYER_POTION_IDS

PARTIAL_IDS = list(reversed(PRAYER_POTION_IDS[1:]))


def decant_prayer_plan(s, need, reserved):
    full = stock_of(s, need.item)
    partials = []
    for index, item_id in enumerate(PARTIAL_IDS):
        dose = index + 1
        item = 'Prayer potion(' + str(dose) + ')'
        keep = max([0] + [entry.count for entry in reserved if entry.id == item_id or entry.item.lower() == item.lower() or entry.item == '#' + str(item_id)])
        partials.append(Record({'item': item, 'dose': dose, 'keep': keep, 'available': max(0, stock_of(s, item) - keep)}))
    doses = sum([pot.dose * pot.available for pot in partials])
    brew = math.ceil(((need.count - full) * 4 - doses) / 3) if doses < 4 else 0
    needs = []
    remaining = 4
    for pot in partials:
        extra = brew if pot.dose == 3 else 0
        carry = min(pot.available + extra, math.ceil(remaining / pot.dose))
        if not carry:
            continue
        needs.append(Record({'item': pot.item, 'count': pot.keep + pot.available + extra if extra else carry, 'carry': carry}))
        remaining = max(0, remaining - carry * pot.dose)
    return Record({'id': 'quest-decant-prayer', 'label': 'Combine prayer potion doses', 'objective': 'supplies',
                   'script': 'QuestDecantPrayer', 'needs': needs, 'settings': {}, 'output': {'item': need.item, 'count': full + 1}})


class QuestDecantPrayer(LoopingBot):
    def loop(self):
        partials = [item for item in inventory.items() if not item.noted and item.id in PARTIAL_IDS]
        if len(partials) < 2:
            self.request_finish('Need two partial prayer potions to combine')
            return
        first, second = partials[:2]
        if first.use_on(second):
            yield from execution.delay_until(lambda: any([item.slot == first.slot and item.id != first.id for item in inventory.items()]), 4000)


def decant_prayer_activity():
    return define_bot(name='QuestDecantPrayer', create=QuestDecantPrayer)

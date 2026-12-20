"""Banked clue armour from rs2b0t's api/ai/clues/clueArmour.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.tables import item_db
from rs2004.clues.bank_access import open_clue_bank
from rs2004.execution import event_signal
from rs2004.items import equipment, inventory
from rs2004.quests.fight.itembonusdb import ITEM_BONUS_DB

ARMOUR_SLOTS = ['hat', 'torso', 'legs', 'lefthand', 'hands', 'feet', 'back']
ITEMS_BY_ID = {item.id: item for item in item_db()}


def protection(id):
    bonus = ITEM_BONUS_DB.get(id)
    return bonus.stab_defence + bonus.slash_defence + bonus.crush_defence + bonus.range_defence + bonus.magic_defence if bonus else 0


def wear_clue_armour(keep, log):
    ready = yield from bank.wait_ready()
    if not ready:
        return False
    worn = equipment.items()
    two_handed = any([ITEMS_BY_ID.get(item.id) and ITEMS_BY_ID[item.id].two_handed for item in worn])
    stock = sorted(list(set([item.id for item in inventory.items() + bank.items() if item.count > 0 and not item.noted])),
                   key=protection, reverse=True)
    for slot in ARMOUR_SLOTS:
        if slot == 'lefthand' and two_handed:
            continue
        previous = ([item for item in worn if ITEMS_BY_ID.get(item.id) and ITEMS_BY_ID[item.id].slot == slot] or [None])[0]
        score = protection(previous.id) if previous else 0
        for id in stock:
            item = ITEMS_BY_ID.get(id)
            if item is None or item.slot != slot or protection(id) <= score:
                continue
            if event_signal.pending():
                return False
            if inventory.count_by_id(id) <= 0:
                if not bank.withdraw_by_id(id):
                    return False
                drawn = yield from execution.delay_until(lambda: inventory.count_by_id(id) > 0, 2500)
                if not drawn:
                    return False
            equipped = yield from equipment.equip_by_id(id)
            if event_signal.pending():
                return False
            opened = yield from open_clue_bank()
            if not opened:
                return False
            ready = yield from bank.wait_ready()
            if not ready:
                return False
            ready = yield from bank.backpack_ready()
            if not ready:
                return False
            leftover = previous if equipped else item
            if leftover and leftover.name and not keep(leftover.name) and inventory.count_by_id(leftover.id) > 0:
                deposited = yield from bank.deposit_x_by_id(leftover.id, 1)
                if not deposited:
                    return False
            if equipped:
                log(f'[clue] wearing {item.name}')
                break
            log(f'[clue] could not wear {item.name}, trying the next piece')
    return True

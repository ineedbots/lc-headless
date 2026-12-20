"""Shield replacement from rs2b0t's api/acquisition/DragonShield.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.combat import is_edible_food
from rs2004.execution import event_signal
from rs2004.items import equipment, inventory
from rs2004.quests.defs.dragonslayer.areas import DS_ID, DS_NPC
from rs2004.quests.exec.primitives import talk_strict
from rs2004.traversal import traversal


def dragon_shield_worn():
    return any([item.slot == 5 and item.id == DS_ID.SHIELD for item in equipment.items()])


def replace_missing_dragon_shield(bank_tile, food, log, stop):
    if dragon_shield_worn() or inventory.count_by_id(DS_ID.SHIELD) > 0:
        return True
    ready = yield from bank.wait_ready()
    if not ready:
        return False
    if bank.count_by_id(DS_ID.SHIELD) > 0:
        return True
    ready = yield from bank.backpack_ready(log=log)
    if not ready:
        return False
    if inventory.count_by_id(DS_ID.SHIELD) > 0:
        return True
    pack = inventory.items()
    spare = None
    if inventory.is_full():
        spare = ([item for item in pack if is_edible_food(item, food)] + [item for item in pack if not item.noted] + [None])[0]
    if spare:
        deposited = yield from bank.deposit_x_by_id(spare.id, spare.count)
        if not deposited:
            return False
    if inventory.is_full():
        stop('The backpack needs a free slot to collect a Dragonfire shield.')
        return False
    closed = yield from bank.close()
    if not closed:
        return False
    log('Collecting a replacement Dragonfire shield from Duke Horacio in Lumbridge Castle.')
    arrived = yield from traversal.walk_resilient(DS_NPC.DUKE, radius=2, attempts=4, timeout_ms=300000, log=log)
    if not arrived:
        if not event_signal.pending():
            stop('Could not reach Duke Horacio for a Dragonfire shield.')
        return False
    yield from talk_strict('Duke Horacio', ["I seek a shield that will protect me from the dragon's breath."], log)
    received = yield from execution.delay_until(lambda: inventory.count_by_id(DS_ID.SHIELD) > 0, 4000)
    if not received:
        if not event_signal.pending():
            stop('Duke Horacio did not give a Dragonfire shield. Check that Oziach has told this character about the shield in Dragon Slayer.')
        return False
    equipped = yield from equipment.equip_by_id(DS_ID.SHIELD)
    if not equipped or not dragon_shield_worn():
        stop('Could not equip the Dragonfire shield from Duke Horacio.')
        return False
    arrived = yield from traversal.walk_resilient(bank_tile, radius=2, attempts=4, timeout_ms=300000, log=log)
    opened = yield from bank.open_nearest('Bank booth', 'Use-quickly') if arrived else _failed()
    ready = yield from bank.wait_ready() if opened else _failed()
    if not ready:
        stop('Could not finish restocking at the bank after collecting the Dragonfire shield.')
        return False
    if spare and not is_edible_food(spare, food):
        repacked = yield from bank.withdraw_x_by_id(spare.id, spare.count)
        if not repacked:
            stop(f'Could not repack {spare.name} after collecting the Dragonfire shield.')
            return False
    return True


def _failed():
    yield from ()
    return False

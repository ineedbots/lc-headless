"""Casting and supply preparation for Horror from the Deep (rs2b0t, MIT)."""

from rs2004.catalogs.places import nearest_altar
from rs2004.catalogs.record import Record
from rs2004.catalogs.tables import item_db
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.items import equipment
from rs2004.tabs import prayer
from rs2004.quests.engine.types import quest_step
from rs2004.quests.fight.itembonusdb import ITEM_BONUS_DB
from rs2004.quests.defs.horror.areas import HD_ID
from rs2004.quests.defs.horror.dungeon import leave_for_supplies
from rs2004.quests.defs.horror.food import BOSS_FOOD, fight_food
from rs2004.quests.defs.horror.prayer import PRAYER_DOSES, count_doses, doses_for, MELEE_PRAYER_LEVEL, MISSILES_PRAYER_LEVEL
from rs2004.reach import reach

ITEMS = {item.id: item for item in item_db()}
STAFF = [1381, 1387, 1383, 1385, 1389, 1379, 772]
BATTLESTAFF = [1397, 1393, 1395, 1399, 1391, 3053]
MYSTIC = [1405, 1401, 1403, 1407, 3054]
ROBES = [577, 581, 1033, 1035, 426, 428, 544, 542, 540, 538]
HATS = [579, 1017, 656, 658, 660, 662, 664, 2900, 2910, 2920, 2930, 2940]
AMULETS = [1727, 1478, 616, 1704, 1706, 1708, 1710, 1712, 1731]
CAVERN_ITEMS = [HD_ID.KEY, HD_ID.COINS, HD_ID.TINDERBOX, HD_ID.MOLTEN_GLASS, HD_ID.SWAMP_TAR,
                HD_ID.DAGGER, HD_ID.ARROW, HD_ID.LAW_RUNE, HD_ID.DEATH_RUNE, HD_ID.CHAOS_RUNE,
                HD_ID.FIRE_RUNE, HD_ID.EARTH_RUNE, HD_ID.AIR_RUNE, HD_ID.WATER_RUNE, 558] + [food.id for food in BOSS_FOOD] + [p.id for p in PRAYER_DOSES]


def exit_for_kit():
    return quest_step('custom', name='leave the lighthouse to prepare for the cavern fight', run=leave_for_supplies)


def make_room(snap, inside):
    if inside:
        return exit_for_kit()
    if any([id not in CAVERN_ITEMS for id in (snap.inv_ids or {})]):
        return quest_step('deposit', keep=[], keep_ids=CAVERN_ITEMS)
    caps = [{'id': id, 'qty': 1} for id in [HD_ID.KEY, HD_ID.TINDERBOX, HD_ID.MOLTEN_GLASS, HD_ID.SWAMP_TAR, HD_ID.DAGGER]
            if (snap.inv_ids or {}).get(id, 0) > 1]
    if caps:
        return quest_step('deposit', keep=[], keep_ids=CAVERN_ITEMS, caps=caps)
    return quest_step('wait', reason='need more pack space for the cavern fight kit')


def score(id):
    bonus = ITEM_BONUS_DB.get(id)
    return bonus.magic_attack * 100 + bonus.prayer if bonus else 0


def casting_gear(snap, inside):
    level = min(snap.attack or 0, snap.magic or 0)
    staves = ([1409] if level >= 50 else []) + (MYSTIC if level >= 40 else []) + (BATTLESTAFF if level >= 30 else []) + STAFF
    worn = list(snap.worn_ids or [])
    splitbark = [3385, 3387, 3389, 3391, 3393] if min(snap.magic or 0, snap.defence or 0) >= 40 else []
    boots = [2579] if (snap.magic or 0) >= 20 else []
    choices = [id for id in staves + ROBES + HATS + AMULETS + boots + splitbark
               if (snap.inv_ids or {}).get(id, 0) or (not inside and (snap.bank_ids or {}).get(id, 0))]

    def is_staff(id):
        return id in staves or (id in ITEMS and 'staff' in ITEMS[id].name.lower())

    for id in sorted(choices, key=score, reverse=True):
        item = ITEMS.get(id)
        if item is None:
            continue
        current = ([other for other in worn if other in ITEMS and ITEMS[other].slot == item.slot] or [None])[0]
        if current is not None and score(current) >= score(id) and (item.slot != 'righthand' or is_staff(current)):
            continue
        if (snap.inv_ids or {}).get(id, 0):
            return quest_step('custom', name='equip ' + item.name, run=lambda log: equipment.equip_by_id(id))
        return quest_step('withdraw', items=[{'name': item.name, 'id': id, 'qty': 1}])
    if not any([is_staff(id) for id in worn]):
        return quest_step('buy', item='Staff of air', qty=1,
                          shop=Record({'npc': 'Zaff', 'anchor': Tile(3203, 3434, 0)}), est_gp=2000)
    for id in worn:
        item = ITEMS.get(id)
        bonus = ITEM_BONUS_DB.get(id)
        if item and bonus and bonus.magic_attack < 0:
            if snap.free_slots == 0:
                return make_room(snap, inside)
            return quest_step('custom', name='remove ' + item.name + ' for spellcasting',
                              run=lambda log: equipment.unequip(item.name))
    if not any([id in ITEMS and ITEMS[id].slot != 'righthand' and score(id) >= 100 for id in worn]):
        return quest_step('buy', item='Wizards hat', qty=1,
                          shop=Record({'npc': 'Betty', 'anchor': Tile(3012, 3259, 0)}), est_gp=10)
    return None


def restore_prayer(log):
    here = game.tile()
    altar = nearest_altar(here) if here else None
    if altar is None:
        return False
    result = yield from reach.loc_op(altar.loc, 'Pray-at', altar.tile, prayer.full, log=log)
    return result == 'done'


def boss_kit(snap, junior, inside):
    from rs2004.quests.defs.horror.supplies import prayer_kit
    if (snap.magic or 0) < 13:
        return quest_step('wait', reason='the cavern fight requires Magic 13 for Fire Strike')
    level = snap.prayer_level or 0
    required = MELEE_PRAYER_LEVEL if junior else MISSILES_PRAYER_LEVEL
    if level < required:
        return quest_step('wait', reason=f'the cavern fight requires Prayer {required}')
    if snap.prayer is None:
        return quest_step('wait', reason='waiting for prayer points')
    if not inside and not snap.bank_known:
        return quest_step('scan_bank')
    refill = doses_for(level, snap.prayer, level)
    if refill and not inside:
        return quest_step('custom', name='restore full prayer at an altar', run=restore_prayer)
    if inside and count_doses(snap.inv_ids) < refill:
        return exit_for_kit()
    step = fight_food(snap, inside)
    if step is None:
        step = casting_gear(snap, inside)
    if step is None:
        step = prayer_kit(snap, junior, level)
    if inside and step and step.kind != 'custom' and not (step.kind == 'wait' and not step.prepare_items and not step.prepare_food):
        return exit_for_kit()
    slots = sum([item['qty'] for item in step.items]) if step and step.kind == 'withdraw' else (1 if step and step.kind == 'buy' else 0)
    if slots > (snap.free_slots if snap.free_slots is not None else 28):
        return make_room(snap, inside)
    return step

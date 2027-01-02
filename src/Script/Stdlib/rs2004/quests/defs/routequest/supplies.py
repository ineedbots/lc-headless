"""Kit and provisioning for In Search of the Myreque.

The quest needs six carried steel weapons for Cyreg/Curpile/Veliaf, six planks
(three given to Cyreg, three consumed repairing the rope bridge) with 30 steel
nails and a hammer, a druid pouch with at least 5 charges, and coins for the
10gp boat fare.  Sources: routequest_morton.rs2, routequest_hollow.rs2,
routequest_myreque.rs2, quest_routequest.rs2 and quest_druidspirit.rs2.
"""

import math
from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.items import inventory
from rs2004.quests.defs.routequest.areas import FOODS, RQ_ID, RQ_NAME, RQ_STAGE, can_bank_at, in_cave_region, in_hollows_surface
from rs2004.quests.food import quest_food

__all__ = [
    'KIT', 'TOOLS', 'FOOD_TARGET', 'COIN_TARGET', 'COIN_FLOOR',
    'held_id', 'banked_id', 'held_name', 'banked_name', 'food_names', 'food_held',
    'kit_step', 'provision', 'fill_pouch',
]

WEAPON_KIT = [
    Record({'id': RQ_ID.STEEL_LONGSWORD, 'name': RQ_NAME.STEEL_LONGSWORD, 'qty': 1}),
    Record({'id': RQ_ID.STEEL_SWORD, 'name': RQ_NAME.STEEL_SWORD, 'qty': 2}),
    Record({'id': RQ_ID.STEEL_DAGGER, 'name': RQ_NAME.STEEL_DAGGER, 'qty': 1}),
    Record({'id': RQ_ID.STEEL_MACE, 'name': RQ_NAME.STEEL_MACE, 'qty': 1}),
    Record({'id': RQ_ID.STEEL_WARHAMMER, 'name': RQ_NAME.STEEL_WARHAMMER, 'qty': 1}),
]
PLANK_KIT = [Record({'id': RQ_ID.WOODPLANK, 'name': RQ_NAME.WOODPLANK, 'qty': 6})]
BRIDGE_KIT = [
    Record({'id': RQ_ID.NAILS, 'name': RQ_NAME.NAILS, 'qty': 30}),
    Record({'id': RQ_ID.HAMMER, 'name': RQ_NAME.HAMMER, 'qty': 1}),
]
COIN_KIT = [Record({'id': RQ_ID.COINS, 'name': RQ_NAME.COINS, 'qty': 10})]

# What a fully prepared pack carries; exposed for pre-staging and documentation.
KIT = WEAPON_KIT + [Record({'id': RQ_ID.WOODPLANK, 'name': RQ_NAME.WOODPLANK, 'qty': 6})] + BRIDGE_KIT + [
    Record({'id': RQ_ID.DRUID_POUCH, 'name': RQ_NAME.DRUID_POUCH, 'qty': 5}),
    Record({'id': RQ_ID.DRUID_POUCH_EMPTY, 'name': RQ_NAME.DRUID_POUCH_EMPTY, 'qty': 1}),
    Record({'id': RQ_ID.MORT_MYRE_FUNGI, 'name': RQ_NAME.MORT_MYRE_FUNGI, 'qty': 6}),
    Record({'id': RQ_ID.COINS, 'name': RQ_NAME.COINS, 'qty': 10}),
]

# Lower-case fragments kept through the engine's spillover/resume logic.
TOOLS = [
    'steel longsword', 'steel sword', 'steel dagger', 'steel mace', 'steel warhammer',
    'plank', 'steel nails', 'nails', 'hammer', 'druid pouch', 'coins', 'mort myre fungi',
]

FOOD_TARGET = 8
COIN_TARGET = 100
COIN_FLOOR = 10


def held_id(snap, id):
    count = None if snap.inv_ids is None else snap.inv_ids.get(id)
    return count if count is not None else 0


def banked_id(snap, id):
    if not snap.bank_known or snap.bank_ids is None:
        return 0
    count = snap.bank_ids.get(id)
    return count if count is not None else 0


def held_name(snap, name):
    count = None if snap.inv is None else snap.inv.get(name.lower())
    return count if count is not None else 0


def banked_name(snap, name):
    if not snap.bank_known or snap.bank is None:
        return 0
    count = snap.bank.get(name.lower())
    return count if count is not None else 0


def food_names():
    configured = quest_food.name.strip() if quest_food.name is not None else None
    names = []
    seen = set()
    for name in ([configured] if configured else []) + list(FOODS):
        if name.lower() not in seen:
            seen.add(name.lower())
            names.append(name)
    return names


def food_held(snap):
    return sum([held_name(snap, name) for name in food_names()])


def _withdraw(items):
    return Record({'kind': 'withdraw', 'items': items})


def _scan_bank():
    return Record({'kind': 'scan_bank'})


def _wait(reason):
    return Record({'kind': 'wait', 'reason': reason})


def _pouch_step(snap):
    """Get the druid pouch to at least 12 charges (buffer for ghasts crossing Mort Myre), 3 fungi per Fill."""
    charges = held_id(snap, RQ_ID.DRUID_POUCH)
    if charges >= 12:
        return None
    empty = held_id(snap, RQ_ID.DRUID_POUCH_EMPTY)
    if charges > 0 or empty > 0:
        have_fungi = held_id(snap, RQ_ID.MORT_MYRE_FUNGI)
        if have_fungi >= 3:
            return Record({'kind': 'custom', 'name': 'fill the druid pouch', 'run': fill_pouch})
        if not snap.bank_known:
            return _scan_bank()
        bank_fungi = banked_id(snap, RQ_ID.MORT_MYRE_FUNGI)
        if bank_fungi <= 0:
            return _wait(f'druid pouch has {charges} charges and needs more Mort myre fungi; none in bank')
        if snap.free_slots is not None and snap.free_slots <= 0:
            return _wait('pack is full and the druid pouch needs Mort myre fungi to refill')
        take = min(3, bank_fungi)
        return _withdraw([{'name': RQ_NAME.MORT_MYRE_FUNGI, 'id': RQ_ID.MORT_MYRE_FUNGI, 'qty': take}])
    if not snap.bank_known:
        return _scan_bank()
    bank_pouch = banked_id(snap, RQ_ID.DRUID_POUCH)
    if bank_pouch >= 12:
        return _withdraw([{'name': RQ_NAME.DRUID_POUCH, 'id': RQ_ID.DRUID_POUCH, 'qty': 12}])
    bank_empty = banked_id(snap, RQ_ID.DRUID_POUCH_EMPTY)
    if bank_empty > 0:
        bank_fungi = banked_id(snap, RQ_ID.MORT_MYRE_FUNGI)
        if bank_fungi >= 3:
            return _withdraw([
                {'name': RQ_NAME.DRUID_POUCH_EMPTY, 'id': RQ_ID.DRUID_POUCH_EMPTY, 'qty': 1},
                {'name': RQ_NAME.MORT_MYRE_FUNGI, 'id': RQ_ID.MORT_MYRE_FUNGI, 'qty': 3},
            ])
    if bank_pouch > 0:
        return _withdraw([{'name': RQ_NAME.DRUID_POUCH, 'id': RQ_ID.DRUID_POUCH, 'qty': bank_pouch}])
    return _wait('no druid pouch (charged or empty) in the pack or bank')


def fill_pouch(log):
    """Fill the druid pouch one 3-fungi batch per call, up to 12 charges."""
    if inventory.count_by_id(RQ_ID.DRUID_POUCH) >= 12:
        return True
    pouch = None
    for item in inventory.items():
        if item.id == RQ_ID.DRUID_POUCH or item.id == RQ_ID.DRUID_POUCH_EMPTY:
            pouch = item
            break
    if not pouch:
        log('fill pouch: no druid pouch in the pack')
        return False
    fungi = inventory.count_by_id(RQ_ID.MORT_MYRE_FUNGI)
    if fungi < 3:
        log(f'fill pouch: only {fungi} Mort myre fungi held, a Fill needs 3')
        return False
    fungi_before = fungi
    charges_before = inventory.count_by_id(RQ_ID.DRUID_POUCH)
    if not pouch.interact('Fill'):
        log('fill pouch: the Druid pouch refused the Fill option')
        return False

    def changed():
        return inventory.count_by_id(RQ_ID.MORT_MYRE_FUNGI) < fungi_before or inventory.count_by_id(RQ_ID.DRUID_POUCH) != charges_before

    advanced = yield from execution.delay_until(changed, 6000)
    if not advanced:
        log('fill pouch: Fill consumed no fungi and added no charges')
        return False
    yield from execution.delay_ticks(1)
    return inventory.count_by_id(RQ_ID.DRUID_POUCH) > charges_before


def _wants_for(stage, tile):
    wants = []
    if stage < RQ_STAGE.ENTER_CUTSCENE:
        wants.extend(WEAPON_KIT)
    planks = 0
    if stage < RQ_STAGE.BOATMAN_REPAIRED:
        planks = 6
    if planks > 0:
        wants.append(Record({'id': RQ_ID.WOODPLANK, 'name': RQ_NAME.WOODPLANK, 'qty': planks}))
    # Inside the Hollows the 3 planks/30 nails are consumed rung by rung, so do not demand a full kit after stage 20.
    if stage < RQ_STAGE.BOATMAN_REPAIRED:
        wants.extend(BRIDGE_KIT)
    # Keep boat fare while outside the Hollows/caves so a death can re-enter; no need inside.
    safe_zone = in_hollows_surface(tile) or in_cave_region(tile)
    if stage < RQ_STAGE.FOUND_EXIT and not safe_zone:
        wants.extend(COIN_KIT)
    return wants


def kit_step(snap, stage, tile):
    """One bank/kit step, or None when the pack has what this stage needs."""
    if stage >= RQ_STAGE.COMPLETE:
        return None
    if stage < RQ_STAGE.BOATMAN_REPAIRED:
        pouch = _pouch_step(snap)
        if pouch is not None:
            return pouch
    wants = _wants_for(stage, tile)
    items = []
    shortages = []
    for want in wants:
        have = held_id(snap, want.id)
        if have >= want.qty:
            continue
        if not snap.bank_known:
            return _scan_bank()
        bank = banked_id(snap, want.id)
        need = want.qty - have
        if bank <= 0:
            shortages.append(f'{want.name} x{need}')
            continue
        request = need
        if want.id == RQ_ID.COINS:
            request = max(need, COIN_TARGET - have)
        take = min(request, bank)
        if take > 0:
            items.append({'name': want.name, 'id': want.id, 'qty': take})
        if take < need:
            shortages.append(f'{want.name} x{need - take} more')
    if len(shortages) > 0:
        return _wait(f'missing quest kit: {", ".join(shortages)}; bank it or pre-stage the kit')
    if len(items) > 0:
        return _withdraw(items)
    # Optional food float, only from open ground so a sealed cave never sends the walker at a booth.
    if stage < RQ_STAGE.SAVED_MYREQUE and can_bank_at(tile):
        want_food = FOOD_TARGET - food_held(snap)
        if want_food > 0:
            if not snap.bank_known:
                return _scan_bank()
            food = None
            for name in food_names():
                if banked_name(snap, name) > 0:
                    food = name
                    break
            free = snap.free_slots if snap.free_slots is not None else 0
            if food is not None and free > 0:
                qty = min(want_food, banked_name(snap, food), free)
                if qty > 0:
                    return _withdraw([{'name': food, 'qty': qty}])
    return None


def provision(snap):
    """Public kit/prep entry: the next step to stock the bank kit, or None."""
    stage = snap.progress.stage if snap.progress is not None else snap.stage
    if stage is None:
        stage = RQ_STAGE.NOT_STARTED
    return kit_step(snap, stage, snap.tile)

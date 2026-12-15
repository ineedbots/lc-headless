"""Ported from rs2b0t's src/bot/api/ai/quests/exec/room.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.record import Record
from rs2004.game import reader
from rs2004.items import inventory

__all__ = ['cache_stackable', 'deposit_for_room', 'room_for_withdraw']

from rs2004.quests.engine.room import describe_trims, pack_holdings, plan_room_trims, withdraw_slots

stackable_ids = None


def cache_stackable(id):
    """Stackability from the object cache, read once it has loaded."""
    global stackable_ids
    if stackable_ids is None:
        catalog = reader.obj_catalog()
        if len(catalog) == 0:
            return False
        stackable_ids = set([obj.id for obj in [obj for obj in catalog if obj.stackable]])
    return (id in stackable_ids)


def pack_name(id):
    _v1 = (([item for item in inventory.items() if item.id == id] or [None])[0].name if ([item for item in inventory.items() if item.id == id] or [None])[0] is not None else None)
    return (_v1 if _v1 is not None else '')


def bank_trims(trims, log):
    """Banks the trims at an open bank and draws back the copies each keeps; false when a kept count did not come back, logging the count the pack holds."""
    ids = set([trim.id for trim in trims])
    yield from bank.deposit_all_matching(lambda name, id: (id in ids))
    yield from execution.delay_until(lambda: all([inventory.count_by_id(trim.id) == 0 for trim in trims]), 4000)
    for trim in trims:
        if trim.keep > 0:
            yield from bank.withdraw_x_by_id(trim.id, trim.keep)
    yield from execution.delay_until(lambda: all([inventory.count_by_id(trim.id) >= trim.keep for trim in trims]), 4000)
    short = [trim for trim in trims if inventory.count_by_id(trim.id) < trim.keep]
    for trim in short:
        label = trim.name or 'obj ' + str(trim.id)
        log(f"room: kept {inventory.count_by_id(trim.id)} {label} of the {trim.keep} meant to stay; the redraw came up short")
    return len(short) == 0


def deposit_for_room(room, keep, log):
    """A deposit's room rule: when the deposit left fewer than `room` free slots, bank the kept surplus `keep` names and draw back what each keeps. Returns the trims it banked, none when the room is already there or nothing kept is surplus, and `ok` false when a redraw came up short."""
    short = room - inventory.free()
    if short <= 0:
        return Record({'trims': [], 'ok': True})
    trims = plan_room_trims(pack_holdings(inventory.items()), short, keep, None, pack_name)
    if len(trims) == 0:
        log(f'the deposit leaves {inventory.free()} free slots of the {room} it is for, and nothing it keeps is surplus')
        return Record({'trims': [], 'ok': True})
    _w2 = yield from bank_trims(trims, log)
    if not (_w2):
        log(f'banking for room left a kept count short; {inventory.free()} free slots now')
        return Record({'trims': trims, 'ok': False})
    log(f'banked what is kept beyond need for room: {describe_trims(trims)}; {inventory.free()} free slots now')
    return Record({'trims': trims, 'ok': True})


def room_for_withdraw(step, log):
    """Makes room at an open bank for a withdrawal that would not fit, banking only the kept surplus its `room` names; `ok` false when a redraw came up short."""
    if not step.room:
        return Record({'trims': [], 'ok': True})
    pack = pack_holdings(inventory.items())
    counts = {_k: _v for _k, _v in [[id, held.count] for id, held in list(pack.items())]}
    short = withdraw_slots(step.items, counts, cache_stackable) - inventory.free()
    if short <= 0:
        return Record({'trims': [], 'ok': True})
    kit_need = {}
    for line in step.items:
        item = Record(line) if isinstance(line, dict) else line
        if item.id is not None:
            _v4 = kit_need.get(item.id)
            _v5 = counts.get(item.id)
            kit_need[item.id] = ((_v4 if _v4 is not None else 0)) + item.qty + ((_v5 if _v5 is not None else 0))
    trims = plan_room_trims(pack, short, step.room, kit_need, pack_name)
    if len(trims) == 0:
        return Record({'trims': trims, 'ok': True})
    _w6 = yield from bank_trims(trims, log)
    if not (_w6):
        log(f'banking for the kit\'s room left a kept count short; {inventory.free()} free slots now')
        return Record({'trims': trims, 'ok': False})
    log(f'banked what is kept beyond need for the kit: {describe_trims(trims)}; {inventory.free()} free slots now')
    return Record({'trims': trims, 'ok': True})

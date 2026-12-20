"""Ported from rs2b0t's src/bot/api/ai/quests/defs/princeali/supplies.ts (MIT, see thirdparty/rs2b0t)."""

import time
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog
from rs2004.items import inventory
from rs2004.quests.defs.princeali.areas import PA_ITEM
from rs2004.quests.pickaxe import quest_pickaxes
from rs2004.quests.exec.primitives import drive_dialog, goto_npc, talk_strict
from rs2004.tabs import quests


__all__ = ['PURSE_FLOOR', 'PURSE_TOP', 'held', 'banked', 'owned', 'held_item', 'has_any_pickaxe', 'scan_bank', 'withdraw_from', 'from_bank', 'buy_item', 'grab_item', 'source_coins']

PURSE_FLOOR = 150
PURSE_TOP = 1000
PICKAXE_IDS = [pickaxe.id for pickaxe in quest_pickaxes]


def held(snap, id):
    _v1 = (snap.inv_ids or {}).get(id)
    return (_v1 if _v1 is not None else 0)


def banked(snap, id):
    _v2 = (snap.bank_ids or {}).get(id)
    return (_v2 if _v2 is not None else 0)


def owned(snap, id):
    return held(snap, id) + banked(snap, id)


def held_item(id):
    _v3 = ([item for item in inventory.items() if item.id == id] or [None])[0]
    return (_v3 if _v3 is not None else None)


def has_any_pickaxe(snap):
    return any([held(snap, id) > 0 or (((id in (snap.worn_ids or set())) if (id in (snap.worn_ids or set())) is not None else False)) for id in PICKAXE_IDS])


def scan_bank():
    return Record({'kind': 'scan_bank'})


def withdraw_from(items):
    """No `bank`, so openBankLeg uses the nearest branch to wherever the route has reached."""
    return Record({'kind': 'withdraw', 'items': items})


def from_bank(snap, item, qty=1):
    """Pack, then bank, then nothing, for anything the caller makes itself."""
    short = qty - held(snap, item.id)
    if short <= 0:
        return None
    if not snap.bank_known:
        return scan_bank()
    in_bank = banked(snap, item.id)
    return (withdraw_from([{'name': item.name, 'id': item.id, 'qty': min(short, in_bank)}]) if in_bank > 0 else None)


def buy_item(snap, item, qty, shop, unit_gp):
    short = qty - held(snap, item.id)
    if short <= 0:
        return None
    _v4 = from_bank(snap, item, qty)
    return (_v4 if _v4 is not None else Record({'kind': 'buy', 'item': item.name, 'qty': short, 'shop': shop, 'est_gp': short * unit_gp}))


def grab_item(snap, item, anchor):
    if held(snap, item.id) > 0:
        return None
    _v5 = from_bank(snap, item, 1)
    return (_v5 if _v5 is not None else Record({'kind': 'grab_ground', 'item': item.name, 'anchor': anchor, 'wait_if_missing': True}))


def source_coins(snap, floor, top):
    purse = held(snap, PA_ITEM.COINS.id)
    if purse >= floor:
        return None
    if not snap.bank_known:
        return scan_bank()
    available = banked(snap, PA_ITEM.COINS.id)
    if available <= 0:
        return Record({'kind': 'wait', 'reason': 'no coins in the bank for shops, dialogue purchases and the toll gate'})
    return withdraw_from([{'name': PA_ITEM.COINS.name, 'id': PA_ITEM.COINS.id, 'qty': min(top - purse, available)}])


NED_VOYAGE_WAIT_MS = 45 * 60000
_voyage_seen = None


def is_ned_voyage_menu(options):
    return any(['so are you going to take me to crandor' in text.lower() for text in options])


def ned_on_voyage(seen, now, status):
    return seen is not None and status != 'complete' and now - seen < NED_VOYAGE_WAIT_MS


def ask_ned(stop, log):
    global _voyage_seen
    reached = yield from goto_npc(stop, [], log)
    if not reached:
        return False
    talked = yield from talk_strict(stop.npc, stop.prefer, log)
    if talked:
        result = yield from drive_dialog(stop.prefer, log, stop.gap_ms)
        return result
    if is_ned_voyage_menu(chat_dialog.options()):
        _voyage_seen = time.time() * 1000
        log('Ned is waiting for the Dragon Slayer voyage')
        yield from drive_dialog(['So are you still up to sailing this ship?'], log)
    return False


def ned_step(stop, what):
    if ned_on_voyage(_voyage_seen, time.time() * 1000, quests.status('Dragon Slayer')):
        return Record({'kind': 'wait', 'reason': f'Ned is hired for Dragon Slayer. Sail to Crandor or bank a {what}.'})
    return Record({'kind': 'custom', 'name': f'ask Ned for a {what}', 'run': lambda log: ask_ned(stop, log)})

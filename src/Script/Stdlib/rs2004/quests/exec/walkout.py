"""Leaving a stranded quest area, from rs2b0t quests/exec/walkout.ts (MIT, see thirdparty/rs2b0t)."""

import time
from rs2004.catalogs.record import Record
from rs2004.game import game, skills
from rs2004.items import inventory, equipment
from rs2004.navigation import navigator
from rs2004.quests.engine.stranded import MAX_POCKET_CHAIN, TELEPORT_SENDS, bank_route_verdict, left_tile, payable_teleports, pocket_at
from rs2004.quests.exec.steps import run_maybe
from rs2004.tabs import quests
from rs2004.traversal import nearest_banks, execute_teleport_hop, _bank_tile


def bank_route(tile):
    answers = []
    for bank in nearest_banks(tile)[:6]:
        path = navigator.find_path(tile, _bank_tile(bank), use_teleport_catalog=False, policy={'use_teleports': False})
        answers.append(path)
        if path.ok or path.reason != 'unreachable':
            break
    return bank_route_verdict(answers)


def leave_strand(modules, ledger, log):
    start = game.tile()
    if not start or ledger.held(start, time.time() * 1000) or bank_route(start) != 'stranded':
        return False
    here = start
    for hop in range(MAX_POCKET_CHAIN):
        pocket = pocket_at(modules, here)
        if not pocket or ledger.leave_held(pocket.name, here, time.time() * 1000):
            break
        log(f'leaving {pocket.name}')
        out = yield from run_maybe(pocket.leave(log))
        here = game.tile() or here
        if not out or pocket.contains(here):
            ledger.note_leave_failed(pocket.name, here, time.time() * 1000)
            break
        ledger.clear_leave(pocket.name)
        if bank_route(here) != 'stranded':
            return True
    pocket = pocket_at(modules, here)
    counts = {}
    for item in inventory.items():
        if item.name:
            key = item.name.lower()
            counts[key] = counts.get(key, 0) + item.count
    pack = Record({'items': counts, 'magic': skills.effective('magic'), 'from_': here,
                   'quest_done': lambda name: quests.status(name) == 'complete',
                   'worn': [item.name for item in equipment.items() if item.name]})
    ways = payable_teleports(pack, pocket.contains if pocket else None)
    for way in ways[:TELEPORT_SENDS]:
        landed = yield from execute_teleport_hop(way, log)
        if landed and left_tile(here, game.tile() or here):
            return True
    ledger.note(here, 'no route back to a bank', time.time() * 1000)
    return False

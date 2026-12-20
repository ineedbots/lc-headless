"""Carrier, bank and tool provisioning for rs2b0t's TickWoodcutter (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.bank import bank, banking
from rs2004.catalogs import AXES
from rs2004.catalogs.tool_acquire import AXE_SHOP_COSTS, BOB_VENDOR, BROKEN_AXE
from rs2004.dialogue import chat_dialog
from rs2004.entities import locs, npcs
from rs2004.game import game, skills
from rs2004.items import inventory, equipment
from rs2004.trade import shop
from rs2004.traversal import traversal
from bots.gathering.three_tick import AXE_SPAWN, KNIFE_SPAWN, take_ground
from bots.gathering.tick_manip import fletching_level_for_log, is_fletchable_log_name, FLETCHABLE_LOG_NAMES

AXE_NAMES = [axe.name for axe in AXES]
TREE_LOGS = {'oak': 'Oak logs', 'willow': 'Willow logs', 'maple tree': 'Maple logs',
             'yew': 'Yew logs', 'magic tree': 'Magic logs'}


def carrier_name(tree, level):
    name = TREE_LOGS.get(tree.strip().lower(), 'Logs')
    return name if level >= fletching_level_for_log(name) else 'Logs'


def usable_carrier_names(tree, level):
    preferred = carrier_name(tree, level)
    return [preferred] + [name for name in FLETCHABLE_LOG_NAMES if name != preferred and level >= fletching_level_for_log(name)]


def make_one(name):
    return 8889 if name.lower() == 'logs' else 8874


def logs():
    return [i for i in inventory.items() if not i.noted and is_fletchable_log_name(i.name)]


def carrier(preferred):
    level = skills.level('fletching')
    usable = [i for i in logs() if level >= fletching_level_for_log(i.name)]
    for name in [preferred, 'Logs']:
        for item in usable:
            if item.name == name:
                return item
    return usable[0] if usable else None


def drop_extra(keep, limit):
    extras = [i for i in logs() if i.slot != keep.slot]
    for item in extras[:limit]:
        item.interact('Drop')
    return len(extras[:limit])


def has_axe():
    return any([equipment.contains(n) or inventory.contains(n) for n in AXE_NAMES])


def restock(bot):
    stand = bot.stand
    if stand is None:
        return
    reached = yield from traversal.walk_resilient(stand, radius=2, attempts=2, timeout_ms=90000, log=bot.log)
    if not reached:
        return
    opened = yield from banking.open(stand=stand, log=bot.log)
    if not opened:
        return
    ready = yield from bank.wait_ready(5000)
    if ready:
        ready = yield from bank.backpack_ready()
        if not ready:
            yield from bank.close()
            return
        kept = carrier(bot.active)
        yield from bank.deposit_all_matching(lambda name, id: is_fletchable_log_name(name) and (kept is None or id != kept.id))
        if kept and inventory.count_by_id(kept.id) > 1:
            deposited = yield from bank.deposit_x_by_id(kept.id, inventory.count_by_id(kept.id) - 1)
            if not deposited:
                yield from bank.close()
                return
        residue = [item for item in logs() if kept is None or item.id != kept.id]
        if residue:
            yield from bank.close()
            return
        yield from bank.set_note_mode(False)
        if not has_axe():
            for name in AXE_NAMES:
                if bank.count(name):
                    yield from bank.withdraw_x(name, 1)
                    break
        if not inventory.contains('Knife') and bank.count('Knife'):
            yield from bank.withdraw_x('Knife', 1)
        for name in usable_carrier_names(bot.tree_name, skills.level('fletching')):
            if carrier(bot.active):
                break
            if bank.count(name):
                yield from bank.withdraw_x(name, 1)
                break
        if bot.acquire and not has_axe():
            need = min(200 - inventory.count('Coins'), bank.count('Coins'))
            if need > 0:
                yield from bank.withdraw_x('Coins', need)
    yield from bank.close()


def visit_bob(bot):
    broken = inventory.first(BROKEN_AXE)
    coins = inventory.count('Coins')
    choices = [n for n in AXE_NAMES if n in AXE_SHOP_COSTS and AXE_SHOP_COSTS[n] <= coins]
    if broken is None and not choices:
        return
    reached = yield from traversal.walk_resilient(BOB_VENDOR.stand, radius=3, attempts=2, timeout_ms=120000, log=bot.log)
    if not reached:
        return
    bob = npcs.query().name('Bob').nearest()
    if broken is not None and bob is not None and broken.use_on(bob):
        for _ in range(10):
            if has_axe():
                return
            if chat_dialog.can_continue():
                yield from chat_dialog.continue_()
            elif chat_dialog.options():
                yield from chat_dialog.choose_option('Yes')
            else:
                yield from execution.delay_ticks(1)
    if choices and not has_axe():
        opened = yield from shop.open('Bob')
        if opened:
            yield from shop.buy(choices[0], 1)
            yield from shop.close()


def provision(bot):
    yield from restock(bot)
    if not has_axe() and bot.acquire:
        yield from visit_bob(bot)
    if not has_axe() and game.tile().distance_to(AXE_SPAWN) <= 60:
        yield from take_ground(bot, AXE_NAMES, AXE_SPAWN)
    if not inventory.contains('Knife') and game.tile().distance_to(KNIFE_SPAWN) <= 60:
        yield from take_ground(bot, ['Knife'], KNIFE_SPAWN)
    if not has_axe() or not inventory.contains('Knife'):
        bot.request_finish('Missing axe or knife')
        return
    if carrier(bot.preferred) is not None:
        return
    if inventory.is_full():
        bot.request_finish('No room for a carrier log')
        return
    if game.tile().distance_to(bot.anchor) > bot.radius:
        yield from bot.return_to_camp()
    names = ['Tree', 'Dead tree'] if bot.preferred == 'Logs' else [bot.tree_name]
    trees = locs.query().name(*names).action('Chop down').results()
    nearby = [t for t in trees if bot.anchor.distance_to(t.tile()) <= 40]
    nearby.sort(key=lambda t: t.distance())
    for tree in nearby[:6]:
        if tree.interact('Chop down'):
            held = yield from execution.delay_until_ticks(lambda: inventory.contains(bot.preferred), 20)
            if held:
                return
    bot.log('Waiting for a carrier tree')
    yield from execution.delay_ticks(5)

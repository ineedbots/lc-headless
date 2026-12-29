"""Quest woodcutting yields to the random event guardian when an Ent takes a tree."""

from rs2004 import execution
from rs2004.catalogs.gathering import is_ent_npc_id
from rs2004.entities import npcs
from rs2004.execution import event_signal
from rs2004.items import inventory, equipment

AXES = [tier + ' axe' for tier in ['rune', 'adamant', 'mithril', 'black', 'steel', 'iron', 'bronze']]


def axe_held():
    return any([(item.name or '').lower() in AXES for item in inventory.items() + equipment.items()])


def tree_stands(tree):
    at = tree.tile()
    return not npcs.query().where(lambda npc: is_ent_npc_id(npc.id) and npc.tile().distance_to(at) <= 1).exists()


def chop_stopped(log):
    if not axe_held():
        log('no axe left to chop with')
        return True
    return event_signal.pending()


def chop_tree(tree, got, timeout_ms):
    if not tree.interact('Chop down'):
        return False
    yield from execution.delay_until(lambda: got() or event_signal.pending() or not axe_held() or not tree_stands(tree), timeout_ms)
    return got()

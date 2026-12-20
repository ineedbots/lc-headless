"""Ported from rs2b0t's src/bot/api/ai/quests/defs/legends/totem.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.entities import locs, npcs
from rs2004.game import game
from rs2004.items import inventory
from rs2004.quests.defs.legends.areas import EVIL_TOTEMS, FERTILE_SOILS, LQ_ID, LQ_LOC, LQ_LOC_ID, LQ_NPC
from rs2004.quests.defs.legends.fight import fight
from rs2004.quests.defs.legends.jungle import enter_jungle, talk_gujuo
from rs2004.quests.defs.legends.scene import clear_boxes, drive_until, held_id, modal_text, settle_scene, use_on_loc
from rs2004.traversal import traversal

__all__ = ['grow_totem_pole', 'replace_evil_totem', 'take_gilded_totem', 'ask_for_more_seeds']

PLANT_ATTEMPTS = 3
TREE_CHANGE_MS = 8000


def nearest_of(tiles):
    here = game.tile()
    if not here:
        return tiles[0]
    return (sorted(list(tiles), key=lambda a: a.distance_to(here)) or [None])[0]


def tree_at(id, soil):
    return locs.query().within(6).where(lambda loc: loc.id == id and loc.tile().equals(soil)).nearest()


def use_on_tree(item_id, tree_id, soil):
    target = tree_at(tree_id, soil)
    item = ([entry for entry in inventory.items() if entry.id == item_id] or [None])[0]
    return not not item and not not target and item.use_on(target)
    if False:
        yield


def find_soil(log):
    here = game.tile()
    if not here:
        return None
    soils = sorted(list(FERTILE_SOILS), key=lambda a: a.distance_to(here))
    for soil in soils:
        _w1 = yield from traversal.walk_resilient(soil.translate(-1, 0), radius=0, attempts=2, timeout_ms=180000, log=log)
        if not (_w1):
            continue
        yield from settle_scene()
        if tree_at(LQ_LOC_ID.FERTILE_SOIL, soil):
            return soil
    return None


def grow_totem_pole(log):
    if held_id(LQ_ID.TOTEM_POLE) > 0:
        return True
    _w2 = yield from enter_jungle(log)
    if not (_w2):
        return False
    if held_id(LQ_ID.RUNE_AXE) == 0 or held_id(LQ_ID.GOLD_BOWL_BLESSED_PURE) == 0:
        log('planting needs a rune axe and a full blessed bowl in the pack')
        return False
    soil = yield from find_soil(log)
    if not soil:
        log('could not find an open fertile soil patch')
        return False
    for attempt in range(PLANT_ATTEMPTS):
        _w3 = yield from use_on_tree(LQ_ID.YOMMI_SEEDS_GERM, LQ_LOC_ID.FERTILE_SOIL, soil)
        if not (_w3):
            return False

        def sprouted():
            return tree_at(LQ_LOC_ID.YOMMI_SAPLING, soil) is not None

        _w4 = yield from execution.delay_until(lambda: sprouted() or ('withers and dies' in modal_text()), TREE_CHANGE_MS)
        if not (_w4):
            log('planting produced neither a sapling nor a withered seed')
            return False
        if sprouted():
            break
        yield from clear_boxes()
        if attempt + 1 == PLANT_ATTEMPTS or not held_id(LQ_ID.YOMMI_SEEDS_GERM):
            log('the planted seed withered before it could be watered')
            return False
    for item, target, next_ in [
        [LQ_ID.GOLD_BOWL_BLESSED_PURE, LQ_LOC_ID.YOMMI_SAPLING, LQ_LOC_ID.YOMMI_ADULT],
        [LQ_ID.RUNE_AXE, LQ_LOC_ID.YOMMI_ADULT, LQ_LOC_ID.YOMMI_FELLED],
        [LQ_ID.RUNE_AXE, LQ_LOC_ID.YOMMI_FELLED, LQ_LOC_ID.YOMMI_TRIMMED],
        [LQ_ID.RUNE_AXE, LQ_LOC_ID.YOMMI_TRIMMED, LQ_LOC_ID.YOMMI_TOTEM],
    ]:
        changed = False
        for attempt in range(2):
            if changed:
                break
            yield from use_on_tree(item, target, soil)
            changed = yield from execution.delay_until(lambda: tree_at(next_, soil) is not None, TREE_CHANGE_MS)
        if not changed:
            log(f'Yommi tree at {soil} did not change from {target} to {next_}')
            return False
    carved = tree_at(LQ_LOC_ID.YOMMI_TOTEM, soil)
    if not carved or not (carved.interact('Lift')):
        log('the carved totem would not lift')
        return False
    _result5 = yield from execution.delay_until(lambda: held_id(LQ_ID.TOTEM_POLE) > 0, 12000)
    return _result5


TOTEM_FIGHT_MS = 420000


# Why: the first time the new pole touches an evil one the demon comes out, and the second time, after he's dead, swaps them.
def replace_evil_totem(log):
    """Put the new pole on an evil totem, fighting whatever comes out of it."""
    if held_id(LQ_ID.TOTEM_POLE) == 0:
        return True
    _w9 = yield from enter_jungle(log)
    if not (_w9):
        return False
    totem = nearest_of(EVIL_TOTEMS)
    _w10 = yield from traversal.walk_resilient(totem, radius=3, attempts=3, timeout_ms=180000, log=log)
    if not (_w10):
        return False
    yield from settle_scene()

    def enemy_near(name):
        return npcs.query().name(name).action('Attack').within(14).exists()

    for attempt in range(6):
        if held_id(LQ_ID.TOTEM_POLE) == 0:
            return True
        if not enemy_near(LQ_NPC.NEZIKCHENED):
            yield from use_on_loc(LQ_ID.TOTEM_POLE, Record({'name': LQ_LOC.TOTEM_POLE, 'near': totem, 'within': 8, 'id': LQ_LOC_ID.EVIL_TOTEM}), [], lambda: held_id(LQ_ID.TOTEM_POLE) == 0 or enemy_near(LQ_NPC.NEZIKCHENED), log)
            yield from clear_boxes()
        if held_id(LQ_ID.TOTEM_POLE) == 0:
            return True
        # Why: with Viyeldi alive the demon comes alone; kill whatever is swinging.
        for name in [LQ_NPC.SAN_TOJALON, LQ_NPC.IRVIG_SENAY, LQ_NPC.RANALPH_DEVERE, LQ_NPC.NEZIKCHENED]:
            if enemy_near(name):
                yield from fight(Record({'npc': name, 'done': lambda: not enemy_near(name), 'ms': TOTEM_FIGHT_MS}), log)
        yield from execution.delay_ticks(4)
    log('the evil totem would not take the new pole')
    return False


GIFT_PREFER = ['Ok thanks for your help.', 'Do you have any news?']
take_gilded_totem = talk_gujuo(GIFT_PREFER, lambda: held_id(LQ_ID.GILDED_TOTEM) > 0, 120000)
SEEDS_AGAIN_PREFER = ['I need more Yommi tree seeds.', 'Ok, thanks...']


def ask_for_more_seeds(log):
    """Ask Ungadulu for a fresh set of seeds after the last one withered."""
    if held_id(LQ_ID.YOMMI_SEEDS) > 0 or held_id(LQ_ID.YOMMI_SEEDS_GERM) > 0:
        return True
    shaman = npcs.query().name(LQ_NPC.UNGADULU).within(12).nearest()
    if not shaman:
        log('Ungadulu is not in range for more seeds')
        return False
    if not (shaman.interact('Talk-to')):
        return False
    _result11 = yield from drive_until(lambda: held_id(LQ_ID.YOMMI_SEEDS) > 0, SEEDS_AGAIN_PREFER, log, 90000)
    return _result11

"""Make room for fight food by banking supplies the quest has finished using."""

import math
from rs2004.catalogs.record import Record
from rs2004.quests.armour import QUEST_ARMOUR, MELEE_ARMOUR_IDS
from rs2004.quests.defs.legends.areas import GEM_CUTS, GEM_ROCKS, LQ_ID, LQ_STAGE
from rs2004.quests.defs.legends.supplies import KEEP_IDS, LQ_FOODS, banked_name, dress_for_combat, held, held_food

BOOK_ONLY = [gem.id for gem in GEM_ROCKS] + [gem.uncut for gem in GEM_CUTS] + [LQ_ID.SOUL_RUNE, LQ_ID.MIND_RUNE]
ARMOUR_IDS = [piece.id for piece in QUEST_ARMOUR] + list(MELEE_ARMOUR_IDS)


def room_for_food(snap, bank=None):
    book_done = held(snap, LQ_ID.BOOK_OF_BINDING) > 0 or (snap.stage or 0) >= LQ_STAGE.DEFEATED_NEZI_FIRE
    ids = list(BOOK_ONLY) if book_done else []
    if dress_for_combat(snap, bank) is None:
        ids += ARMOUR_IDS
    return [id for id in set(ids) if held(snap, id) > 0]


def food_room(snap, want, bank=None):
    if (snap.free_slots is None or snap.free_slots > 0) or not snap.bank_known or held_food(snap) >= math.ceil(want / 2):
        return None
    if not any([banked_name(snap, food) > 0 for food in LQ_FOODS]):
        return None
    out = room_for_food(snap, bank)
    if not out:
        return None
    return Record({'kind': 'deposit', 'keep': list(LQ_FOODS), 'keep_ids': [id for id in KEEP_IDS if id not in out], 'bank': bank})

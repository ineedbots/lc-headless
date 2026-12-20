"""Food planning for the lighthouse fights, ported from rs2b0t (MIT)."""

from rs2004.catalogs.combat import food_heal_amount
from rs2004.quests.engine.types import quest_step
from rs2004.quests.food import FOOD_FLOAT, QUEST_FOOD_ITEMS, ration_loadout


def is_boss_food(name):
    return food_heal_amount(name) >= 12


BOSS_FOOD = [item for item in QUEST_FOOD_ITEMS if is_boss_food(item.name)]


def fight_food(snap, inside):
    def held(item):
        if snap.inv_ids is not None and item.id in snap.inv_ids:
            return snap.inv_ids[item.id]
        return snap.inv.get(item.name.lower(), 0)

    def available(item):
        if not is_boss_food(item.name):
            return 0
        return held(item) + (0 if inside else (snap.bank_ids or {}).get(item.id, 0))

    wanted = ration_loadout(FOOD_FLOAT, available)
    if not inside:
        caps = []
        for item in QUEST_FOOD_ITEMS:
            qty = sum([portion.qty for portion in wanted if portion.item.id == item.id])
            if (snap.inv_ids or {}).get(item.id, 0) > qty:
                caps.append({'id': item.id, 'qty': qty})
        if caps:
            return quest_step('deposit', keep=[], keep_ids=list((snap.inv_ids or {}).keys()), caps=caps)
    for portion in wanted:
        if portion.qty > held(portion.item):
            return quest_step('withdraw', items=[{'id': portion.item.id, 'name': portion.item.name,
                                                  'qty': portion.qty - held(portion.item)}])
    if sum([portion.qty for portion in wanted]) >= FOOD_FLOAT:
        return None
    return quest_step('wait', reason='restock food for the Dagannoth Mother',
                      prepare_food={'item': 'Lobster', 'count': FOOD_FLOAT})

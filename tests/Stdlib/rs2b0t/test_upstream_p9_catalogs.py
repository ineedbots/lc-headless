"""Shared generated rows preserve the existing bot adapters and pack budgets."""

from rs2004.catalogs._production import BOW_TIERS, DRAGONHIDE_SLOTS, DRAGONHIDE_TIERS, SMELTING_RECIPES
from bots.account_leveler.equipment import bows, ranged_armour
from bots.rangingguild.logic import BOWS, best_bow
from bots import smelter_bot as furnace
from bots import superheater as spell


def bow_consumers():
    expect(len(BOW_TIERS)).to_be(12)
    expect([(b.name, b.level) for b in BOWS]).to_equal([(b.item, b.level) for b in bows])
    expect([b.id for b in bows]).to_equal([row['id'] for row in BOW_TIERS])
    expect(best_bow(49, lambda name: True)).to_be('Yew shortbow')
    expect(best_bow(50, lambda name: name.endswith('longbow'))).to_be('Magic longbow')
    expect(best_bow(1, lambda name: name == 'Longbow')).to_be('Longbow')


test('both bow consumers retain ordered tiers, IDs and level boundaries', bow_consumers)


def smelting_consumers():
    expect(len(SMELTING_RECIPES)).to_be(8)
    for row in SMELTING_RECIPES:
        hot = spell.recipe_for_bar(row['bar'])
        cold = furnace.recipe_for_bar(row['bar'])
        expect(hot.level).to_be(cold.level)
        expect(hot.ingredients).to_equal([(part.ore, part.per_bar) for part in cold.ingredients])
        expect(spell.primary_ore(hot)).to_be(furnace.primary_ore(cold))
    bronze = spell.recipe_for_bar('Bronze')
    rune = spell.recipe_for_bar('Rune')
    expect(spell.bars_per_trip(bronze)).to_be(13)
    expect(spell.bars_per_trip(bronze, True)).to_be(13)
    expect(spell.bars_per_trip(rune)).to_be(3)
    expect(spell.bars_per_trip(rune, True)).to_be(2)
    expect(furnace.withdraw_for(furnace.recipe_for_bar('Steel'), lambda name: 1)).to_equal([])
    expect(spell.recipe_for_bar('Blurite').level).to_be(13)
    expect(furnace.recipe_for_bar('Blurite')).to_be(None)


test('shared ore ratios preserve furnace and fuel-dependent spell pack limits', smelting_consumers)


def dragonhide_consumers():
    expect(DRAGONHIDE_SLOTS).to_equal(['body', 'chaps', 'vambraces'])
    expect([row['level'] for row in DRAGONHIDE_TIERS]).to_equal([70, 60, 50, 40])
    from bots.account_leveler.record import Record
    stock = {'#1135': 1, '#1099': 1, '#1065': 1, 'dragonhide body': 1,
             'dragonhide chaps': 1, 'dragon vambraces': 1}
    # The public planner uses names and exact IDs; populate names from the canonical item rows.
    from rs2004.catalogs import item_db
    for row in item_db():
        if row.id in [1135, 1099, 1065]:
            stock[row.name.lower()] = 1
    snapshot = Record({'levels': {'ranged': 40, 'defence': 40}, 'quests': {},
                       'stock': stock, 'unavailable_items': [], 'market_item': None})
    kit = ranged_armour(snapshot)
    expect([need.id for need in kit]).to_equal([1099, 1065])
    snapshot.quests['Dragon Slayer'] = True
    expect([need.id for need in ranged_armour(snapshot)]).to_equal([1135, 1099, 1065])
    snapshot.levels['defence'] = 39
    expect([need.id for need in ranged_armour(snapshot)]).to_equal([1099, 1065])


test('shared dragonhide tiers preserve body quest and defence gates', dragonhide_consumers)


def staff_offers():
    from bots.account_leveler.offers import supply_offer, purchase_budget
    from rs2004.catalogs import shop_db
    for name in ['Staff of air', 'Staff of fire']:
        offer = supply_offer(name)
        expect(offer.keeper).to_be('Zaff')
        expect(offer.item.name).to_be(name)
        expect(offer.item.baseline).to_be(2)
        expect(offer.shop.sell).to_be(1000)
        expect(offer.shop.delta).to_be(20)
        expect(purchase_budget(offer, 1)).to_be(9000)
    expect(any([row['obj'] == 'battlestaff' for row in shop_db()['staffshop']['items']])).to_be(False)
    expect(any([row['obj'] == 'battlestaff' for row in shop_db()['memberstaffshop']['items']])).to_be(True)


test('exported Zaff shops preserve staff supply budgets and members stock', staff_offers)

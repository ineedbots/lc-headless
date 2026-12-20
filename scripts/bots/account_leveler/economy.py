"""Optional surplus sales and self-supplied thousand-unit production rotation."""

from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of, requirement_key
from bots.account_leveler.market_supply import lot_size

SALE = 'sell-seers-surplus'
LOT = 1000


def economy_reserve(item, supplier_only=False):
    from bots.account_leveler.rune_training import RUNE_TARGETS
    lower = item.lower()
    if supplier_only:
        from bots.gathering.fish_cook import is_cooked_fish_name
        if lower.startswith('raw ') and (is_cooked_fish_name(lower[4:]) or lower in ['raw giant carp', 'raw lava eel', 'raw karambwanji']):
            return None
        if lower.endswith(' rune') or lower.endswith(' arrow'):
            return 1000
        from rs2004.market.catalog import worth_stocking, tradeable
        from rs2004.catalogs import item_db
        if not worth_stocking(item):
            return None
        if lot_size(item, 1000) == 1000:
            return 0
        if any([row.get('name', '').lower() == lower and row.get('slot') and tradeable(row.get('id')) for row in item_db()]):
            return 0
        return None
    for name, count in RUNE_TARGETS.items():
        if lower == name.lower():
            return count
    if lower.endswith(' ore') or lower in ['coal', 'limpwurt root', 'unicorn horn', 'snape grass', 'white berries', "red spiders' eggs", 'dragon scale dust', 'unicorn horn dust']:
        return 100
    return None


def sale_quantity(item, banked, supplier_only=False):
    reserve = economy_reserve(item, supplier_only)
    if reserve is None or banked < 1000 + reserve + (1 if supplier_only and reserve else 0):
        return 0
    return max(0, banked - reserve) // LOT * LOT


def sale_plan(s, memory):
    from rs2004.market import live_catalog
    from bots.jive_market_dumper import dumpables
    if not s.seers_world or s.sell_surplus is False:
        return None
    banked = s.bank_stock if s.bank_stock is not None else s.stock
    rows = [Record({'id': int(key[1:]), 'count': count}) for key, count in banked.items() if key.startswith('#') and count >= LOT]
    for row in dumpables(rows, live_catalog()):
        quantity = sale_quantity(row.name, row.count, bool(s.supplier_only))
        activity_id = SALE + ':#' + str(row.id)
        if quantity < 1 or memory.cooldowns.get(activity_id, 0) > s.now or not (row.stackable or row.noted_id is not None):
            continue
        return Record({'id': activity_id, 'label': 'Sell ' + str(quantity) + ' ' + row.display_name, 'objective': 'economy',
                       'script': 'MarketSeller', 'settings': {'item_id': row.id, 'quantity': quantity, 'supplier_only': bool(s.supplier_only)},
                       'needs': [], 'travel': Tile(2725, 3491, 0)})
    return None


def supplier_production(s, memory, random):
    from rs2004.catalogs import item_db
    snapshot = Record(s._fields)
    snapshot.market_item = None
    snapshot.unavailable_items = list(s.unavailable_items or []) + [row.get('name').lower() for row in item_db() if row.get('slot') and stock_of(s, row.get('name')) == 0]
    s = snapshot
    from bots.account_leveler.methods import producer
    from bots.account_leveler.catalog import WOODS, FISH
    from bots.account_leveler.crowding import crowd_blocked
    products = ['Coal', 'Iron ore', 'Bronze bar', 'Iron bar', 'Steel bar', 'Rune essence', 'Flax']
    products += [wood.item for wood in WOODS]
    if s.sell_surplus is False:
        products += ['Raw ' + fish.food.lower() for fish in FISH if s.levels.get('fishing') >= fish.level]
    if s.quests.get('Rune Mysteries Quest'):
        from bots.account_leveler.rune_training import RUNE_TARGETS
        products += list(RUNE_TARGETS.keys())
    candidates = []
    banked = s.bank_stock if s.bank_stock is not None else s.stock
    for item in products:
        reserve = economy_reserve(item, bool(s.supplier_only))
        if s.sell_surplus is False and item.lower().startswith('raw '):
            reserve = 0
        if reserve is None:
            continue
        owned = banked.get(item.lower(), 0)
        first_sale = LOT + reserve + (1 if s.supplier_only and reserve else 0)
        count = first_sale if owned < first_sale else (owned // LOT + 1) * LOT
        plan = producer(s, 'economy', Record({'item': item, 'count': count}), memory, random)
        if not plan or plan.prerequisite_levels or not plan.output or plan.output.item != item or crowd_blocked(plan, memory, s.now):
            continue
        if memory.cooldowns.get(plan.id, 0) > s.now or any([stock_of(s, requirement_key(need)) < need.count and not (plan.script == 'Woodcutter' and need.item == 'Knife') for need in plan.needs]):
            continue
        if plan.quest or plan.script in ['ReclaimLawTalisman', 'AIOQuester']:
            continue
        plan.output.count = count
        plan.objective = 'economy'
        candidates.append((1 if plan.id in memory.recent else 0, count - owned, random(), plan))
    for plan in processing_plans(s):
        reserve = economy_reserve(plan.output.item, bool(s.supplier_only))
        if reserve is None:
            continue
        if memory.cooldowns.get(plan.id, 0) > s.now or crowd_blocked(plan, memory, s.now):
            continue
        if any([stock_of(s, requirement_key(need)) < need.count for need in plan.needs]):
            continue
        owned = banked.get(requirement_key(plan.output).lower(), 0)
        first_sale = LOT + reserve + (1 if s.supplier_only and reserve else 0)
        plan.output.count = first_sale if owned < first_sale else (owned // LOT + 1) * LOT
        if plan.script == 'PotionMaker':
            plan.settings['output_count'] = plan.output.count
        candidates.append((1 if plan.id in memory.recent else 0, plan.output.count - owned, random(), plan))
    from bots.account_leveler.combat import combat_plan
    from bots.account_leveler.combat_progression import training_tier
    tier = training_tier(s.levels)
    hunts = [('Giant', 'Big bones'), ('Chaos druid', 'Herb')]
    if tier == 0:
        hunts.append(('Chicken', 'Feather'))
    if tier < 3:
        hunts.append(('Cow', 'Cow hide'))
    if s.sell_surplus is not False:
        hunts += [('Guard', 'Steel arrow'), ('Fire giant', 'Rune arrow')]
    for target, item in hunts:
        if economy_reserve(item, bool(s.supplier_only)) is None:
            continue
        plan = feather_plan(s, memory, random) if target == 'Chicken' else combat_plan(s, 'attack', memory, random, '#199' if item == 'Herb' else item, target)
        if plan is None or any([stock_of(s, requirement_key(need)) < need.count for need in plan.needs]):
            continue
        plan.objective = 'economy'
        from rs2004.catalogs._drops import DROP_DB
        plan.settings['loot'] = [name for name in DROP_DB.get(target, []) if economy_reserve(name, True) is not None]
        plan.settings['bury_bones'] = False
        plan.settings['bury_big_bones'] = False
        plan.settings['solve_clues'] = False
        plan.settings['bank_every_minutes'] = 8
        key = '#199' if item == 'Herb' else item.lower()
        owned = banked.get(key, 0)
        reserve = economy_reserve(item, bool(s.supplier_only))
        first_sale = LOT + reserve + (1 if s.supplier_only and reserve else 0)
        plan.output = Record({'item': item, 'id': 199 if item == 'Herb' else None,
                              'count': first_sale if owned < first_sale else (owned // LOT + 1) * LOT})
        candidates.append((1 if plan.id in memory.recent else 0, plan.output.count - owned, random(), plan))
    for plan in supplier_dragons(s, memory, random):
        owned = banked.get(requirement_key(plan.output).lower(), 0)
        candidates.append((1 if plan.id in memory.recent else 0, plan.output.count - owned, random(), plan))
    candidates = [row for row in candidates if not sale_cooling(row[3].output, memory, s.now)]
    candidates.sort(key=lambda row: (row[0], row[1], row[2]))
    return candidates[0][3] if candidates else None


def supplier_dragons(s, memory, random):
    from bots.account_leveler.dragons import ADULT_DRAGONS, dragon_prayer
    plans = []
    banked = s.bank_stock if s.bank_stock is not None else s.stock
    for camp in ADULT_DRAGONS:
        plan = dragon_prayer(s, memory, random, 'supply', camp.id)
        if plan is None or any([stock_of(s, requirement_key(need)) < need.count for need in plan.needs]):
            continue
        bones = banked.get('dragon bones', 0)
        hides = banked.get('#' + str(camp.hide), 0)
        hide_first = hides % LOT > bones % LOT
        owned = hides if hide_first else bones
        plan.output = Record({'item': 'Dragonhide' if hide_first else 'Dragon bones',
                              'id': camp.hide if hide_first else None, 'count': (owned // LOT + 1) * LOT})
        plan.supply_tier = camp.supply_tier
        plan.settings['bury_bones'] = False
        plans.append(plan)
    return plans


def flax_plan():
    from bots.account_leveler.methods import activity
    plan = activity('economy', 'gather-flax', 'FlaxAIO', Record({'picking': True, 'spinning': False}), [Record({'item': 'Coins', 'count': 200, 'carry': 200})])
    plan.travel = Tile(2725, 3493, 0)
    return plan


def feather_plan(s, memory, random):
    from bots.account_leveler.combat import combat_plan
    plan = combat_plan(s, 'attack', memory, random, 'Feather', 'Chicken')
    if plan is None:
        return None
    plan.food = None
    plan.needs = [need for need in plan.needs if need.equip and stock_of(s, requirement_key(need)) >= need.count]
    plan.settings['food_withdraw'] = 0
    plan.settings['panic_hp'] = 0
    plan.settings['travel_coins'] = 0
    plan.settings['solve_clues'] = False
    plan.settings['bury_bones'] = False
    plan.settings['bury_big_bones'] = False
    plan.settings['bank_every_minutes'] = 8
    return plan


def processing_plans(s):
    from bots.gem_cutter import GEMS
    from bots.account_leveler.methods import activity, tool, banked
    from bots.account_leveler.catalog import WOODS, FISH, POTIONS
    plans = []
    def add(script, name, settings, needs, item_id=None):
        plan = activity('economy', 'supply-' + name.lower().replace(' ', '-'), script, Record(settings), needs)
        plan.output = Record({'item': name, 'id': item_id, 'count': 1000})
        plans.append(plan)
    from bots.bank_fletcher import PRODUCT_OPTIONS, attach_plan_for
    bank_stock = s.bank_stock if s.bank_stock is not None else s.stock
    for product in PRODUCT_OPTIONS:
        recipe = attach_plan_for(product)
        if recipe is None or recipe.product == 'Headless arrow' or s.levels.get('fletching') < recipe.level:
            continue
        reserve = economy_reserve(recipe.product, bool(s.supplier_only))
        if reserve is None:
            continue
        needed = max(1, LOT + reserve + (1 if s.supplier_only and reserve else 0) - bank_stock.get(recipe.product.lower(), 0))
        if all([stock_of(s, ingredient) >= needed for ingredient in recipe.inputs]):
            add('BankFletcher', recipe.product, {'product': product, 'mode': 'auto'}, [banked(ingredient, 1) for ingredient in recipe.inputs])
    for gem in GEMS:
        if s.levels.get('crafting') >= gem.level:
            add('GemCutter', gem.name, {'gems': [gem.name]}, [tool('Chisel'), banked('Uncut ' + gem.name.lower(), 1)], gem.cut_id)
    for metal, level in [('Bronze', 0), ('Iron', 15), ('Steel', 30), ('Mithril', 50), ('Adamantite', 70), ('Runite', 85)]:
        for product, offset, bars in [('Dagger', 0, 1), ('Scimitar', 5, 2), ('Platebody', 18, 5)]:
            if s.levels.get('smithing') >= max(1, min(99, level + offset)):
                add('SmithingBot', ('Adamant' if metal == 'Adamantite' else ('Rune' if metal == 'Runite' else metal)) + ' ' + product.lower(), {'bar': metal, 'product': product}, [tool('Hammer'), banked(metal + ' bar', bars)])
    for fish in FISH:
        if s.levels.get('cooking') >= fish.cooking:
            add('CookBot', fish.food, {'fish': 'Raw ' + fish.food.lower(), 'location': 'Draynor', 'surface': 'Range'}, [banked('Raw ' + fish.food.lower(), 1)])
    from bots.potion_maker import herb_by_name
    for potion in POTIONS:
        if s.levels.get('herblore') < potion.level or not s.quests.get('Druidic Ritual'):
            continue
        herb = herb_by_name(potion.herb)
        if herb is None:
            continue
        from rs2004.catalogs import item_db
        output_id = potion.output_id
        names = [row.get('name') for row in item_db() if row.get('id') == output_id]
        if names:
            add('PotionMaker', names[0], {'herb': potion.herb, 'secondary': potion.secondary, 'output_id': output_id}, [banked(potion.herb, 1), banked('Vial of water', 1), banked(potion.secondary, 1)], output_id)
    from rs2004.catalogs import HERBS
    if s.quests.get('Druidic Ritual'):
        for herb in HERBS:
            if s.levels.get('herblore') >= herb.level:
                add('HerbCleaner', herb.name, {'herbs': [herb.name]}, [banked('#' + str(herb.unid_id), 1)], herb.id)
    add('VialFiller', 'Vial of water', {'bank': 'Falador West', 'buy_vials': False}, [banked('Vial', 1)])
    from bots.herblore_secondaries import SECONDARIES
    for row in SECONDARIES:
        if row.mode in ['buy', 'buy_grind'] or row.name == "Toad's legs":
            continue
        if row.anchor and row.anchor.z >= 3520 and row.anchor.z < 4000 and not s.wilderness:
            continue
        needs = []
        if row.tool_name:
            needs.append(tool(row.tool_name))
        if row.grind_from:
            needs.append(banked(row.grind_from, 1))
        if row.key_name:
            needs.append(tool(row.key_name))
        if row.need_shield:
            needs.append(Record({'item': 'Dragonfire shield', 'count': 1, 'carry': 1, 'equip': True}))
        settings = {'secondary': row.name, 'loadout': ''}
        if row.take_food:
            food = next_food(s)
            if food is None:
                continue
            needs.append(Record({'item': food, 'count': 6, 'carry': 6}))
            settings['food'] = food
            settings['food_withdraw'] = 6
        add('HerbloreSecondaries', row.name, settings, needs)
    return plans


def next_food(s):
    for name in ['Shark', 'Swordfish', 'Lobster', 'Salmon', 'Trout', 'Shrimps']:
        if stock_of(s, name) >= 6:
            return name
    return None



def sale_cooling(output, memory, now):
    from rs2004.market import live_catalog, resolve_by_name
    if output.id is not None:
        return memory.cooldowns.get(SALE + ':#' + str(output.id), 0) > now
    rows = resolve_by_name(live_catalog(), output.item, exact_only=True)
    return any([memory.cooldowns.get(SALE + ':#' + str(row.id), 0) > now for row in rows])

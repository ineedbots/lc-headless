"""Ported from rs2b0t's src/bot/scripts/AccountLeveler/methods.ts (MIT, see thirdparty/rs2b0t)."""

from bots.account_leveler.record import Record
from bots.account_leveler.thieving_recovery import pickpocket_plan
from bots.gem_cutter import GEMS
from bots.jive_crafting import JEWELLERY, sets_per_trip
from bots.gathering.woodcut_kit import usable_carrier_names
from bots.gathering.tick_manip import THREE_TICK_WOODCUT
from bots.account_leveler.offers import supply_offer, purchase_budget
from bots.account_leveler.shopping import SHOPPING_RESERVE
from bots.account_leveler.combat_progression import combat_level
from bots.roguespurse.logic import IDENTIFY_LEVEL, WALL_STAGE, FARE_FLOAT

from rs2004.geometry import Tile

__all__ = ['quest_plan', 'method_for', 'producer']

from bots.account_leveler.combat import combat_plan, food_for
from bots.account_leveler.equipment import gathering_tool, melee_equipment
from bots.account_leveler.locations import locate_method, members_ready
from bots.account_leveler.catalog import FISH, FLETCHING, WOODS, GATHER_WOODS, POTIONS, can_source_wood, can_catch, consumable_batch, next_milestone, smith_product
from bots.account_leveler.types import stock_of, requirement_key
def crafting_tool_available(s, name):
    if stock_of(s, name) > 0:
        return True
    offer = supply_offer(name)
    return offer is not None and name.lower() not in (s.unavailable_items or []) and stock_of(s, 'Coins') >= SHOPPING_RESERVE + purchase_budget(offer, 1)


def jewellery_plan(s, objective):
    choices = sorted(JEWELLERY, key=lambda jewel: jewel.xp, reverse=True)
    jewel = ([candidate for candidate in choices if candidate.level <= s.levels.get('crafting') and (not candidate.gem or stock_of(s, candidate.gem) > 0) and crafting_tool_available(s, candidate.mould)] or [None])[0]
    if jewel is None:
        return None
    bars = 1 if stock_of(s, 'Gold bar') else min(sets_per_trip(jewel), stock_of(s, 'Gold ore') or float('inf'))
    needs = [tool(jewel.mould), banked('Gold bar', bars)] + ([banked(jewel.gem, 1)] if jewel.gem else [])
    return activity(objective, 'craft-' + jewel.label.lower().replace(' ', '-'), 'JiveCrafting', Record({'product': jewel.label}), needs)


def stocked_crafting(s, objective):
    choices = sorted(GEMS, key=lambda gem: gem.xp, reverse=True)
    gem = ([candidate for candidate in choices if candidate.level <= s.levels.get('crafting') and stock_of(s, 'Uncut ' + candidate.name) > 0] or [None])[0]
    if gem and crafting_tool_available(s, 'Chisel'):
        return activity(objective, 'cut-' + gem.key, 'GemCutter', Record({'gems': [gem.name]}), [tool('Chisel'), banked('Uncut ' + gem.name.lower(), 1)])
    return jewellery_plan(s, objective) if stock_of(s, 'Gold bar') else None


def can_train_rogues_purse(s, memory):
    return s.levels.get('herblore') >= IDENTIFY_LEVEL and (s.quests.get('Jungle Potion') or (s.jungle_stage or 0) >= WALL_STAGE) and stock_of(s, 'Coins') >= FARE_FLOAT and not (memory.cooldowns.get('rogues-purse', 0) > s.now)


def rogues_purse_plan(s, objective):
    from rs2004.catalogs import HERBS
    herb = ([candidate for candidate in HERBS if candidate.level <= s.levels.get('herblore') and stock_of(s, '#' + str(candidate.unid_id)) > 0] or [None])[0]
    if herb:
        raw = '#' + str(herb.unid_id)
        count = stock_of(s, raw)
        plan = activity(objective, 'clean-' + herb.name.lower().replace(' ', '-'), 'HerbCleaner', Record({'herbs': [herb.name]}), [banked(raw, count)])
        plan.output = Record({'item': herb.name, 'count': stock_of(s, herb.name) + count})
        return plan
    food = ([name for name in ['Shark', 'Swordfish', 'Lobster', 'Salmon', 'Trout', 'Shrimps'] if stock_of(s, name) >= 5] or [None])[0]
    plan = activity(objective, 'rogues-purse', 'RoguesPurse', Record({}), [Record({'item': 'Coins', 'count': FARE_FLOAT, 'carry': FARE_FLOAT})])
    if food:
        plan.food = food
        plan.needs.append(Record({'item': food, 'count': 5, 'carry': 5}))
    return plan


def banked(item, count=28):
    return (Record({'item': item, 'count': count}))


def tool(item):
    return (Record({'item': item, 'count': 1, 'carry': 1}))


gather_settings = Record({
    'bank': True,
    'tool_acquire': 'Off',
    'bank_teleport': 'Off',
    'tick_manip': 'Off',
    'withdraw_coins': 0,
    'forgetful_bank': False,
})


def activity(objective, id, script, settings, needs=None):
    if needs is None:
        needs = []
    return Record({
        'objective': objective,
        'id': id,
        'label': id.replace('-', ' '),
        'script': script,
        'settings': settings,
        'needs': needs,
    })


def quest_plan(s, objective, id, name, combat=False):
    from bots.account_leveler.dragons import dragon_planks
    from bots.account_leveler.dragon_weapons import zanaris_exit_needs
    from rs2004.quests.defs.dragonslayer.journal import DRAGON_STAGE
    from rs2004.quests.strike import STRIKE_CASTS, strike_spell
    from rs2004.catalogs.combat import runes_per_cast
    dragon = name == 'Dragon Slayer'
    food = 'Lobster' if dragon or combat else food_for(s)
    repaired = (s.dragon_stage or 0) >= DRAGON_STAGE.REPAIRED_SHIP
    coins = 2000
    if dragon:
        coins = 200 if repaired else (max(200, min(15000, stock_of(s, 'Coins'))) if s.dragon_stage else 15000)
    supply = Record(s._fields)
    supply.stock = Record(s.stock._fields if isinstance(s.stock, Record) else s.stock)
    supply.stock['coins'] = max(0, stock_of(s, 'Coins') - coins)
    kit = melee_equipment(supply) if id != 'zanaris' and (id == 'druid' or dragon or combat) else []
    needs = [Record({'item': food, 'count': 24, 'carry': 12}), banked('Coins', coins)] + kit
    if id == 'zanaris':
        needs.extend(zanaris_exit_needs(s) or [])
        for cost in runes_per_cast(strike_spell(s.levels.get('magic')) or 'Wind Strike', []):
            rune = cost['rune']
            count = cost['count']
            existing = [need for need in needs if need.item == rune]
            if existing:
                existing[0].count += count * STRIKE_CASTS
            else:
                needs.append(banked(rune, count * STRIKE_CASTS))
    if not s.wilderness and dragon and not repaired:
        needs.append(Record({'item': 'Plank', 'count': dragon_planks(s), 'carry': dragon_planks(s)}))
    plan = activity(objective, f'quest-{id}', 'AIOQuester', Record({'quests': [id], 'food': food, 'loadout': '', 'gather_wilderness_planks': s.wilderness}), needs)
    plan['quest'] = name
    plan['food'] = food
    return plan


def prerequisite_combat(s, objective, memory, random, levels):
    _v3 = ([(name, level) for name, level in list(levels.items()) if s.levels.get(name) < level] or [None])[0]
    skill = (_v3[0] if _v3 is not None else None)
    if not skill:
        return None
    plan = combat_plan(s, skill, memory, random)
    if plan is None:
        return None
    _merged4 = {}
    for _k, _v in (plan._fields if isinstance(plan, Record) else plan).items():
        _merged4[_k] = _v
    for _k, _v in {'objective': objective, 'prerequisite_levels': {skill: levels.get(skill)}}.items():
        _merged4[_k] = _v
    return (Record(_merged4) if plan else None)


def select_method(s, objective, memory, random):
    if objective in ['magic', 'smithing']:
        from bots.account_leveler.utility_magic import utility_magic_plan
        utility = utility_magic_plan(s, objective)
        if utility:
            return utility
    if objective == 'prayer' and s.bank_ready:
        for bone in ['Dragon bones', 'Babydragon bones', 'Big bones']:
            if stock_of(s, bone) > 0:
                return activity(objective, 'bury-' + bone.lower().replace(' ', '-'), 'BoneBurier', Record({'bone_name': bone}), [banked(bone, min(28, stock_of(s, bone)))])
    from bots.account_leveler.dragons import dragon_food_levels, dragon_prayer, dragon_ready, dragon_supply_levels, next_dragon_quest
    if s.allow_quests != False and objective in ['attack', 'strength', 'defence', 'prayer'] and s.levels.get(objective) < s.target:
        quest = next_dragon_quest(s, memory)
        if quest or objective == 'prayer' and dragon_ready(s) and stock_of(s, 'Dragonfire shield') > 0:
            levels = dragon_food_levels(s)
            if quest and quest.id == 'dragon':
                for skill, level in dragon_supply_levels(s).items():
                    levels[skill] = level
            for req in (quest.requirements.skills or []) if quest else []:
                levels[req.skill] = max(levels.get(req.skill, 0), req.level)
            missing = [(skill, level) for skill, level in levels.items() if s.levels.get(skill) < level]
            if missing:
                skill, level = missing[0]
                plan = select_method(s, skill, memory, random)
                if plan:
                    plan['objective'] = objective
                    plan['prerequisite_levels'] = Record({skill: level})
                    return plan
            elif quest:
                return quest_plan(s, objective, quest.id, quest.name, True)
        if objective == 'prayer':
            plan = dragon_prayer(s, memory, random)
            if plan:
                return plan
    if objective == 'ranged':
        from bots.account_leveler.ranging_guild import ranging_guild_plan
        guild = ranging_guild_plan(s, memory)
        if guild is not None:
            return guild
    if objective in ['attack', 'strength', 'defence', 'hitpoints', 'ranged', 'magic', 'prayer']:
        return combat_plan(s, objective, memory, random)
    elif objective == 'fishing':
        return fish_plan(s, objective)
    elif objective == 'cooking':
        return cook_plan(s, objective)
    elif objective == 'woodcutting':
        return logs_plan(s, objective)
    elif objective == 'firemaking':
        wood = ([w for w in list(reversed(WOODS)) if s.levels.get('firemaking') >= w.level and can_source_wood(s, w.item)] or [None])[0]
        return activity(objective, f"burn-{wood.item.lower().replace(' ', '-')}", 'Firemaker', Record({'log_type': wood.item, 'location': 'Varrock East'}), [tool('Tinderbox'), banked(wood.item)])
    elif objective == 'fletching':
        recipe = ([r for r in list(reversed(FLETCHING)) if s.levels.get('fletching') >= r.level and can_source_wood(s, r.item)] or [None])[0]
        return activity(objective, f"fletch-{recipe.item.lower().replace(' ', '-')}", 'BankFletcher', Record({'mode': 'cut', 'material': recipe.item, 'product': recipe.product}), [tool('Knife'), banked(recipe.item)])
    elif objective == 'mining':
        return ore_plan(s, objective, ('Iron' if s.levels.get('mining') >= 30 else ('Copper' if stock_of(s, 'Copper ore') <= stock_of(s, 'Tin ore') else 'Tin')))
    elif objective == 'smithing':
        if s.levels.get('smithing') >= 60 and (stock_of(s, 'Steel bar') >= 5 or s.levels.get('mining') >= 30):
            return activity(objective, 'smith-steel-platebodies', 'SmithingBot', Record({'bar': 'Steel', 'product': 'Platebody'}), [tool('Hammer'), Record({'item': 'Steel bar', 'count': 25, 'minimum': 5})])
        metal = ('Iron' if s.levels.get('smithing') >= 15 and (s.levels.get('mining') >= 30 or stock_of(s, 'Iron ore') >= 28 or stock_of(s, 'Iron bar') >= 14) else 'Bronze')
        return (activity(objective, f'smith-{metal.lower()}', 'SmithingBot', Record({'bar': metal, 'product': smith_product(s.levels.get('smithing'), metal)}), [tool('Hammer'), banked(f'{metal} bar', 14)]) if stock_of(s, f'{metal} bar') >= 14 else smelt_plan(objective, metal))
    elif objective == 'crafting':
        stocked = stocked_crafting(s, objective)
        if stocked:
            return stocked
        level = s.levels.get('crafting')
        can_tan = max(stock_of(s, 'Cowhide'), stock_of(s, 'Cow hide')) >= 26 and stock_of(s, 'Coins') >= 100
        soft_ready = stock_of(s, 'Leather') >= 26
        if 10 <= level < 28 and not soft_ready and not can_tan:
            return activity(objective, 'pick-and-spin-flax', 'FlaxAIO', Record({'picking': True, 'spinning': True}))
        thread = consumable_batch(s, [Record({'item': 'Thread', 'count': 1})], 100)[0]
        hide = 'Green dragon leather' if level >= 63 and max(stock_of(s, 'Green dragon leather'), stock_of(s, '#1745')) >= 24 else ('Hard leather' if level >= 28 and (stock_of(s, 'Hard leather') >= 26 or can_tan or not soft_ready) else 'Leather')
        market = s.market_item(banked(hide, 26)) if callable(s.market_item) else None
        if combat_level(s.levels) >= 60 and not can_tan and hide != 'Green dragon leather' and stock_of(s, hide) < 26 and market is None:
            jewellery = jewellery_plan(s, objective)
            if jewellery:
                return jewellery
        id = 'craft-soft-leather' if hide == 'Leather' else 'craft-' + hide.lower().replace(' ', '-')
        plan = activity(objective, id, 'LeatherCrafter', Record({'leather_type': hide, 'thread_per_trip': thread.carry}), [tool('Needle'), thread, banked(hide, 24 if hide == 'Green dragon leather' else 26)])
        if level < 10:
            plan.prerequisite_levels = Record({'crafting': min(10, s.target)})
        return plan
    elif objective == 'agility':
        if s.levels.get('agility') >= 15 and s.wilderness:
            food = food_for(s)
            _merged6 = {}
            for _k, _v in (with_food(s, activity(objective, 'edgeville-monkey-bars', 'EdgevilleMonkeyBars', Record({
                'food': food,
                'food_amount': 12,
                'min_food': 1,
                'restock_mode': 'Dungeon ladder (out of food)',
                'loadout': '',
            })))._fields if isinstance(with_food(s, activity(objective, 'edgeville-monkey-bars', 'EdgevilleMonkeyBars', Record({
                'food': food,
                'food_amount': 12,
                'min_food': 1,
                'restock_mode': 'Dungeon ladder (out of food)',
                'loadout': '',
            }))), Record) else with_food(s, activity(objective, 'edgeville-monkey-bars', 'EdgevilleMonkeyBars', Record({
                'food': food,
                'food_amount': 12,
                'min_food': 1,
                'restock_mode': 'Dungeon ladder (out of food)',
                'loadout': '',
            })))).items():
                _merged6[_k] = _v
            for _k, _v in {'wilderness': True}.items():
                _merged6[_k] = _v
            return Record(_merged6)
        return with_food(s, activity(objective, 'gnome-course', 'GnomeCourse', Record({})))
    elif objective == 'thieving':
        return pickpocket_plan(s, objective)
    elif objective == 'herblore':
        if not s.quests.get('Druidic Ritual'):
            if s.allow_quests == False:
                return None
            levels = Record({'attack': 20, 'strength': 20, 'defence': 20, 'hitpoints': 25})
            if any([s.levels.get(skill) < level for skill, level in list(levels.items())]):
                return prerequisite_combat(s, objective, memory, random, levels)
            return quest_plan(s, objective, 'druid', 'Druidic Ritual')
        _v9 = ([p for p in list(reversed(POTIONS)) if s.levels.get('herblore') >= p.level and stock_of(s, p.herb) >= 14 and stock_of(s, p.secondary) >= 14] or [None])[0]
        if (_v9 is None or stock_of(s, 'Vial of water') < 14) and can_train_rogues_purse(s, memory):
            return rogues_purse_plan(s, objective)
        recipe = (_v9 if _v9 is not None else POTIONS[0])
        return activity(objective, f"make-{recipe.herb.lower().replace(' ', '-')}-potions", 'PotionMaker', Record({'herb': recipe.herb, 'secondary': recipe.secondary}), [banked(recipe.herb, 14), banked('Vial of water', 14), banked(recipe.secondary, 14)])
    elif objective == 'runecraft':
        if s.allow_quests == False and not s.quests.get('Rune Mysteries Quest'):
            return None
        if not s.quests.get('Rune Mysteries Quest'):
            return quest_plan(s, objective, 'runemysteries', 'Rune Mysteries Quest')
        from bots.account_leveler.rune_training import RUNE_TARGETS, rune_plan
        from bots.account_leveler.crowding import crowd_blocked
        names = sorted(RUNE_TARGETS.keys(), key=lambda name: stock_of(s, name) / RUNE_TARGETS[name])
        for name in names:
            plan = rune_plan(s, objective, name, memory)
            if plan and not crowd_blocked(plan, memory, s.now):
                return plan
        return None
    else:
        return None


def with_food(s, plan):
    food = food_for(s)
    _merged10 = {}
    for _k, _v in (plan._fields if isinstance(plan, Record) else plan).items():
        _merged10[_k] = _v
    for _k, _v in {'food': food, 'needs': list(plan.needs) + [Record({'item': food, 'count': 24, 'carry': 12})]}.items():
        _merged10[_k] = _v
    return Record(_merged10)


def method_for(s, objective, memory, random):
    selected = select_method(s, objective, memory, random)
    plan = (locate_method(s, selected, memory, random) if selected else None)
    next_ = s.target if plan and plan.script == 'RoguesPurse' else next_milestone(s, objective)
    if plan is None:
        return None
    _merged11 = {}
    for _k, _v in (plan._fields if isinstance(plan, Record) else plan).items():
        _merged11[_k] = _v
    for _k, _v in {'prerequisite_levels': {objective: next_}}.items():
        _merged11[_k] = _v
    return (Record(_merged11) if plan and next_ and not plan.quest and not plan.prerequisite_levels else plan)


def fish_plan(s, objective, raw=None):
    fly_ready = can_catch(s, FISH[1])
    recipe = (([f for f in FISH if f'raw {f.food.lower()}' == raw.lower()] or [None])[0] if raw else (FISH[3] if members_ready(s) and can_catch(s, FISH[3]) else FISH[(1 if s.levels.get('fishing') >= 20 and (s.levels.get('fishing') >= 40 or fly_ready) else 0)]))
    fly = recipe.tool == 'Fly fishing rod'
    bait = (consumable_batch(s, [Record({'item': 'Feather', 'count': 1})], 200) if fly else [])
    _v12 = (bait[0].carry if bait else None)
    _merged13 = {}
    for _k, _v in (gather_settings._fields if isinstance(gather_settings, Record) else gather_settings).items():
        _merged13[_k] = _v
    for _k, _v in {
        'fish_method': recipe.method,
        'location': recipe.location,
        'cook_mode': 'Off',
        'bait_qty': (_v12 if _v12 is not None else 200),
    }.items():
        _merged13[_k] = _v
    return activity(objective, f'fish-{recipe.food.lower()}', 'Fisher', Record(_merged13), [tool(recipe.tool)] + list(bait))


def cook_plan(s, objective, requested=None):
    available = [f for f in list(reversed(FISH)) if s.levels.get('cooking') >= f.cooking and (f.food != 'Lobster' or members_ready(s) or stock_of(s, 'Raw lobster') >= 28)]
    candidates = [fish for fish in available if stock_of(s, f'Raw {fish.food.lower()}') >= 28]
    if not candidates:
        candidates = [fish for fish in available if can_catch(s, fish)]
    food = requested if requested is not None else (candidates[0].food if candidates else FISH[0].food)
    return activity(objective, f'cook-{food.lower()}', 'CookBot', Record({'fish': f'Raw {food.lower()}', 'location': 'Draynor', 'surface': 'Range'}), [banked(f'Raw {food.lower()}')])


def logs_plan(s, objective, requested=None):
    wood = ([candidate for candidate in GATHER_WOODS if candidate.item.lower() == requested.lower()] or [None])[0] if requested else ([candidate for candidate in reversed(WOODS) if candidate.level <= 30 and s.levels.get('woodcutting') >= candidate.level] or [None])[0]
    axe = gathering_tool(s, 'axe')
    knife = tool('Knife')

    def price(need):
        if stock_of(s, requirement_key(need)) > 0:
            return 0
        offer = supply_offer(need.item)
        return purchase_budget(offer, 1) if offer else float('inf')

    tick_chop = stock_of(s, 'Knife') > 0 or stock_of(s, 'Coins') >= SHOPPING_RESERVE + price(axe) + price(knife)
    needs = [axe]
    if tick_chop:
        needs.append(knife)
        carrier = ([name for name in usable_carrier_names(wood.tree, s.levels.get('fletching', 1)) if stock_of(s, name) > 0] or [None])[0]
        if carrier:
            needs.append(tool(carrier))
    settings = Record({key: value for key, value in gather_settings.items()})
    settings.tree_name = wood.tree
    settings.location = wood.location
    settings.burn_mode = 'Off'
    settings.tick_manip = THREE_TICK_WOODCUT if tick_chop else 'Off'
    return activity(objective, 'gather-' + wood.item.lower().replace(' ', '-'), 'Woodcutter', settings, needs)


def ore_plan(s, objective, ore):
    _merged15 = {}
    for _k, _v in (gather_settings._fields if isinstance(gather_settings, Record) else gather_settings).items():
        _merged15[_k] = _v
    for _k, _v in {'rocks': [ore], 'location': 'Southeast Varrock Mine'}.items():
        _merged15[_k] = _v
    return activity(objective, f'mine-{ore.lower()}', 'Miner', Record(_merged15), [gathering_tool(s, 'pickaxe')])


def smelt_plan(objective, metal='Bronze'):
    return activity(objective, f'smelt-{metal.lower()}', 'SmelterBot', Record({'bar': metal}), ([banked('Iron ore')] if metal == 'Iron' else [banked('Copper ore', 14), banked('Tin ore', 14)]))


def producer(s, objective, need, memory, random):
    plan = None
    if '(' in need.item or need.id is not None:
        from rs2004.catalogs import item_db
        rows = item_db()
        recipe = [p for p in POTIONS if p.output_id == need.id or any([row.get('id') == p.output_id and row.get('name', '').lower() == need.item.lower() for row in rows])]
        if recipe:
            recipe = recipe[0]
            if s.levels.get('herblore') < recipe.level or not s.quests.get('Druidic Ritual'):
                return None
            from bots.potion_maker import herb_by_name
            herb = herb_by_name(recipe.herb)
            missing = max(0, need.count - stock_of(s, requirement_key(need)))
            herbs = max(0, missing - stock_of(s, '#' + str(herb.unf_id)))
            needs = [banked(recipe.secondary, missing)]
            if herbs:
                needs += [banked(recipe.herb, herbs), banked('Vial of water', herbs)]
            plan = activity(objective, 'brew-' + str(recipe.output_id), 'PotionMaker', Record({'herb': recipe.herb, 'secondary': recipe.secondary, 'output_id': recipe.output_id, 'output_count': need.count}), needs)
            plan.output = Record({'item': need.item, 'id': recipe.output_id, 'count': need.count})
            return plan
    _case16 = need.item.lower()
    if _case16 == 'flax':
        from bots.account_leveler.economy import flax_plan
        plan = flax_plan() if stock_of(s, 'Coins') >= 200 else None
        if plan:
            plan.objective = objective
    elif _case16 == 'feather':
        from bots.account_leveler.economy import feather_plan
        plan = feather_plan(s, memory, random)
        if plan:
            plan.objective = objective
    elif _case16 == 'law talisman':
        from bots.account_leveler.rune_training import law_talisman
        return law_talisman(s, objective, memory, random)
    elif _case16 in ['air rune', 'water rune', 'earth rune', 'fire rune', 'cosmic rune', 'nature rune', 'law rune']:
        from bots.account_leveler.rune_training import rune_plan
        plan = rune_plan(s, objective, need.item, memory)
    elif _case16 == 'chaos rune':
        from bots.account_leveler.runes import can_steal_chaos
        if not can_steal_chaos(s):
            return None
        plan = pickpocket_plan(s, objective, 'Paladin')
        plan.needs.append(Record({'item': 'Coins', 'count': 200, 'carry': 200}))
    elif _case16 in ['shrimps', 'trout', 'salmon', 'lobster', 'shark']:
        plan = (cook_plan(s, objective, need.item) if s.levels.get('cooking') >= ([f for f in FISH if f.food.lower() == need.item.lower()] or [None])[0].cooking else None)
    elif _case16 in ['raw shrimps', 'raw trout', 'raw salmon', 'raw lobster', 'raw shark']:
        fish = ([f for f in FISH if f'raw {f.food.lower()}' == need.item.lower()] or [None])[0]
        plan = (fish_plan(s, objective, need.item) if s.levels.get('fishing') >= fish.level else None)
    elif _case16 in ['logs', 'oak logs', 'willow logs', 'maple logs', 'yew logs', 'magic logs']:
        plan = (logs_plan(s, objective, need.item) if s.levels.get('woodcutting') >= ([w for w in GATHER_WOODS if w.item.lower() == need.item.lower()] or [None])[0].level else None)
    elif _case16 == 'gold ore':
        plan = ore_plan(s, objective, 'Gold') if s.levels.get('mining') >= 40 and stock_of(s, 'Coins') >= 200 else None
    elif _case16 == 'gold bar':
        plan = activity(objective, 'smelt-gold', 'SmelterBot', Record({'bar': 'Gold'}), [banked('Gold ore', max(1, need.count - stock_of(s, 'Gold bar')))]) if s.levels.get('smithing') >= 40 else None
    elif _case16 in ['mithril ore', 'adamantite ore', 'runite ore']:
        ore, level = {'mithril ore': ('Mithril', 55), 'adamantite ore': ('Adamantite', 70), 'runite ore': ('Runite', 85)}[_case16]
        plan = ore_plan(s, objective, ore) if s.levels.get('mining') >= level else None
    elif _case16 == 'copper ore':
        plan = ore_plan(s, objective, 'Copper')
    elif _case16 == 'tin ore':
        plan = ore_plan(s, objective, 'Tin')
    elif _case16 == 'iron ore':
        plan = (ore_plan(s, objective, 'Iron') if s.levels.get('mining') >= 30 else None)
    elif _case16 in ['unicorn horn', 'limpwurt root', 'uncut diamond', 'big bones', 'babydragon bones']:
        plan = combat_plan(s, objective, memory, random, need.item)
    elif _case16 == 'diamond':
        if s.levels.get('crafting') < 43:
            return None
        plan = activity(objective, 'cut-diamond', 'GemCutter', Record({'gems': ['Diamond']}), [tool('Chisel'), banked('Uncut diamond', 1)])
    elif _case16 == 'coal':
        plan = ore_plan(s, objective, 'Coal') if s.levels.get('mining') >= 30 else None
    elif _case16 == 'steel bar':
        plan = activity(objective, 'smelt-steel', 'SmelterBot', Record({'bar': 'Steel'}), [banked('Iron ore', 9), banked('Coal', 18)]) if s.levels.get('smithing') >= 30 else None
    elif _case16 == 'green dragon leather':
        plan = activity(objective, 'tan-green-dragonhide', 'TannerBot', Record({'hide_type': 'Green dragonhide', 'buy_thread': False, 'coins_per_trip': 1000}), [Record({'item': 'Dragonhide', 'id': 1753, 'count': 26}), Record({'item': 'Coins', 'count': 1000, 'carry': 1000})])
    elif _case16 == 'hard leather':
        plan = activity(objective, 'tan-hard-leather', 'TannerBot', Record({'hide_type': 'Hard leather', 'buy_thread': False, 'coins_per_trip': 100}), [banked('Cow hide', 26), Record({'item': 'Coins', 'count': 100, 'carry': 100})])
    elif _case16 == 'iron bar':
        plan = (smelt_plan(objective, 'Iron') if s.levels.get('smithing') >= 15 else None)
    elif _case16 == 'bronze bar':
        plan = smelt_plan(objective)
    elif _case16 == 'leather':
        plan = activity(objective, 'tan-cow-hides', 'TannerBot', Record({'hide_type': 'Soft leather', 'buy_thread': False, 'coins_per_trip': 100}), [banked('Cow hide', 26), Record({'item': 'Coins', 'count': 100, 'carry': 100})])
    elif _case16 == 'cow hide':
        levels = Record({'attack': 5, 'strength': 5, 'defence': 5, 'hitpoints': 12})
        plan = (prerequisite_combat(s, objective, memory, random, levels) if any([s.levels.get(skill) < level for skill, level in list(levels.items())]) else combat_plan(s, objective, memory, random, 'Cow hide'))
    elif _case16 in ['guam leaf', 'marrentill', 'tarromin', 'harralander', 'ranarr weed', 'irit leaf', 'kwuarm', 'cadantine', 'lantadyme']:
        from rs2004.catalogs import HERBS
        herb = [row for row in HERBS if row.name.lower() == _case16][0]
        plan = activity(objective, 'clean-' + _case16.replace(' ', '-'), 'HerbCleaner', Record({'herbs': [herb.name]}), [banked('#' + str(herb.unid_id), need.count)])
    elif _case16 in ['#199', 'air talisman']:
        plan = combat_plan(s, objective, memory, random, need.item)
    elif _case16 == 'rune essence':
        plan = activity(objective, 'mine-essence', 'EssMiner', Record({}), [gathering_tool(s, 'pickaxe')])
    else:
        from rs2004.catalogs import HERBS
        unid = [row for row in HERBS if '#' + str(row.unid_id) == _case16]
        if unid:
            plan = combat_plan(s, objective, memory, random, need.item)
        else:
            from bots.herblore_secondaries import SECONDARIES as SECONDARY_SOURCES
            source = [row for row in SECONDARY_SOURCES if row.name.lower() == _case16]
            if not source:
                return None
            row = source[0]
            if row.anchor and row.anchor.z >= 3520 and row.anchor.z < 4000 and not s.wilderness:
                return None
            needs = []
            if row.tool_name:
                needs.append(tool(row.tool_name))
            if row.grind_from:
                needs.append(banked(row.grind_from, need.count))
            if row.key_name:
                needs.append(tool(row.key_name))
            if row.need_shield:
                needs.append(Record({'item': 'Dragonfire shield', 'count': 1, 'carry': 1, 'equip': True}))
            plan = activity(objective, 'gather-' + _case16.replace(' ', '-'), 'HerbloreSecondaries', Record({'secondary': need.item, 'loadout': ''}), needs)
            if row.take_food:
                plan = with_food(s, plan)
                plan.settings['food'] = plan.food
                plan.settings['food_withdraw'] = 12
    plan = (locate_method(s, plan, memory, random) if plan else None)
    if plan is None:
        return None
    _merged18 = {}
    for _k, _v in (plan._fields if isinstance(plan, Record) else plan).items():
        _merged18[_k] = _v
    for _k, _v in {'output': Record({'item': need.item, 'count': (max(1000, need.count) if plan.script == 'EssMiner' else need.count)})}.items():
        _merged18[_k] = _v
    return ((plan if plan.prerequisite_levels else Record(_merged18)) if plan else None)

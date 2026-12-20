"""P7 planner, persistence and delegated workflow outcomes."""

import _core
from bots.account_leveler.record import Record
from bots.account_leveler.planner import empty_memory, enabled_skills, plan_next, resolve_activity
from bots.account_leveler.methods import method_for, producer
from bots.account_leveler.crowding import CrowdWatch, crowd_key, spot_crowded, training_area, CROWD_COOLDOWN
from bots.account_leveler.training_potions import potion_doses, training_potion_plans, refresh_potion_batch
from bots.account_leveler.market_supply import read_quote, order_quantity, lot_size
from bots.account_leveler.economy import sale_quantity, supplier_production
from bots.account_leveler.hard_clues import hard_clue_plan, owned_clue_id, prepare_quest
from rs2004.quests.data import quest_record


def snapshot(level=65):
    return Record({'levels': {skill: level for skill in enabled_skills}, 'stock': {'coins': 100000, 'lobster': 100},
                   'quests': {'Lost City': True, 'Druidic Ritual': True, 'Dragon Slayer': True, 'Rune Mysteries Quest': True},
                   'target': 70, 'bank_ready': True, 'wilderness': False, 'now': 1})


def result(value=None):
    return value
    yield


def high_levels():
    s = snapshot()
    assert method_for(s, 'woodcutting', empty_memory(), lambda: 0).settings.get('tree_name') == 'Willow'
    assert method_for(s, 'fletching', empty_memory(), lambda: 0).settings.get('material') == 'Yew logs'
    s.levels['fletching'] = 70
    assert method_for(s, 'fletching', empty_memory(), lambda: 0).settings.get('product') == 'Long bow'
    plan = method_for(s, 'smithing', empty_memory(), lambda: 0)
    assert plan.id.startswith('smith-steel-platebodies')
    assert plan.needs[1].minimum == 5
    s.stock['big bones'] = 3
    assert method_for(s, 'prayer', empty_memory(), lambda: 0).needs[0].count == 3
    s.stock['hard leather'] = 26
    assert method_for(s, 'crafting', empty_memory(), lambda: 0).settings.get('leather_type') == 'Hard leather'


def utility():
    from bots.account_leveler.utility_magic import utility_magic_plan
    s = snapshot()
    s.stock['nature rune'] = 10
    s.stock['fire rune'] = 8
    s.stock['iron ore'] = 3
    s.stock['coal'] = 6
    plan = utility_magic_plan(s, 'smithing')
    assert plan.script == 'Superheater'
    assert plan.settings.get('bar') == 'Steel'
    assert plan.settings.get('use_fire_runes') == True
    assert [need.count for need in plan.needs if need.item == 'Nature rune'] == [2]
    assert [need.count for need in plan.needs if need.item == 'Coal'] == [4]
    s.stock['#855'] = 3
    s.stock['fire rune'] = 15
    plan = utility_magic_plan(s, 'magic')
    assert plan.script == 'Alcher'
    assert plan.settings.get('custom_item') == 'yew_longbow'
    assert [need.count for need in plan.needs if need.item == 'Nature rune'] == [3]
    s.stock['#855'] = 0
    s.stock['iron ore'] = 0
    assert utility_magic_plan(s, 'magic') is None


def potion_batches():
    s = snapshot()
    s.stock['super attack(4)'] = 8
    s.stock['super strength(1)'] = 29
    assert potion_doses(s, 'attack') == 32
    plans = training_potion_plans(s, 'attack')
    assert len(plans) == 1 and plans[0].id == 'stock-super-strength'
    s.stock['#105'] = 80
    plan = refresh_potion_batch(s, plans[0])
    assert [need.count for need in plan.needs if need.item == 'Kwuarm'] == [11]
    assert [need.count for need in plan.needs if need.item == 'Limpwurt root'] == [91]
    s.stock['super strength(4)'] = 100
    assert training_potion_plans(s, 'attack') == []


def crowd():
    watch = CrowdWatch()
    area = Record({'spot': Tile(3200, 3200, 0), 'radius': 10, 'bank': Tile(3210, 3200, 0)})
    players = [Record({'name': name, 'tile': Tile(3201, 3200, 0)}) for name in ['a', 'b', 'self']]
    for now in range(0, 10000, 1000):
        assert not watch.observe(now, area, Tile(3200, 3200, 0), 'self', players)
    assert watch.observe(10000, area, Tile(3200, 3200, 0), 'SELF', players)
    assert not watch.observe(11000, area, Tile(3210, 3200, 0), 'self', players)
    assert not watch.observe(15000, area, Tile(3200, 3200, 0), 'self', players)
    memory = empty_memory()
    memory.cooldowns[crowd_key(area.spot)] = 100 + CROWD_COOLDOWN
    assert spot_crowded(Tile(3208, 3200, 0), memory, 100)
    assert not spot_crowded(Tile(3200, 3200, 1), memory, 100)
    assert not spot_crowded(area.spot, memory, 100 + CROWD_COOLDOWN)
    assert training_area(Record({'script': 'Fisher'})) is None
    assert training_area(Record({'script': 'GreenDragon'})) is None


def crowd_rotation():
    s = snapshot(10)
    s.stock['coins'] = 200
    s.stock['small fishing net'] = 1
    plan = method_for(s, 'woodcutting', empty_memory(), lambda: 0)
    area = training_area(plan)
    memory = empty_memory()
    memory.cooldowns[crowd_key(area.spot)] = 30000
    assert resolve_activity(s, plan, memory, lambda: 0).kind == 'blocked'
    alternative = method_for(s, 'woodcutting', memory, lambda: 0)
    assert alternative is None or crowd_key(training_area(alternative).spot) != crowd_key(area.spot)


def market_rules():
    assert order_quantity('Iron ore', 27) == 1000
    assert lot_size('Diamond', 1) == 1
    assert read_quote('1,000 x Iron ore = 20,000gp (20ea). Trade me.', 'Iron ore', 2000, 1000, 20000, 20).quantity == 1000
    assert read_quote('999 x Iron ore = 19,980gp (20ea). Trade me.', 'Iron ore', 2000, 1000, 20000, 20) is None
    assert read_quote('1,000 x Iron ore = 20,001gp (20ea). Trade me.', 'Iron ore', 2000, 1000, 30000, 20) is None
    assert read_quote('1,000 x Iron ore = 20,000gp (20ea). Give me a moment.', 'Iron ore', 2000, 1000, 30000, 20) is None
    assert read_quote('999999999999999999999999 x Iron ore = 1gp (1ea). Trade me.', 'Iron ore', 2000, 1000, 20000, 20) is None
    assert sale_quantity('Air rune', 2000, True) == 0
    assert sale_quantity('Air rune', 2001, True) == 1000
    assert sale_quantity('Coal', 2099) == 1000
    assert sale_quantity('Coal', 2100) == 2000
    assert sale_quantity('Dramen staff', 1000) == 0
    assert sale_quantity('Raw shark', 3000, True) == 0
    assert sale_quantity('Raw karambwanji', 3000, True) == 0


def clue_requirements():
    s = snapshot()
    s.stock['shark'] = 30
    s.stock['superantipoison(3)'] = 1
    s.stock['dusty key'] = 1
    s.stock['dragonfire shield'] = 1
    s.stock['dragon dagger'] = 1
    s.stock['climbing boots'] = 1
    s.levels['agility'] = 1
    s.stock['#3526'] = 1
    assert owned_clue_id(s.stock) == 3526
    plan = hard_clue_plan(s, empty_memory(), lambda: 0)
    assert plan.objective == 'hard-clues'
    assert plan.prerequisite_levels.get('agility') == 15
    s.levels['agility'] = 15
    plan = hard_clue_plan(s, empty_memory(), lambda: 0)
    assert plan.settings.get('solve_clues') == True
    assert [need.id for need in plan.needs if need.id is not None] == [3105, 3526]
    assert [need.equip for need in plan.needs if need.id == 3105] == [True]
    s.stock['climbing boots'] = 0
    s.quests['Death Plateau'] = True
    recovery = hard_clue_plan(s, empty_memory(), lambda: 0)
    assert recovery.script == 'HardClueAccess' and recovery.output.id == 3105
    s.stock['climbing boots'] = 1
    assert prepare_quest(s, quest_record('crest'), empty_memory(), lambda: 0).reason is not None
    memory = empty_memory()
    memory.cooldowns['hard-clue-hellhounds'] = 30000
    assert hard_clue_plan(s, memory, lambda: 0).reason is not None


def law_recovery():
    s = snapshot()
    s.quests['Troll Stronghold'] = True
    plan = producer(s, 'runecraft', Record({'item': 'Law talisman', 'count': 1}), empty_memory(), lambda: 0)
    assert plan.script == 'ReclaimLawTalisman'
    assert plan.output.item == 'Law talisman'
    assert plan.travel is not None


def supplier_and_old_state():
    s = snapshot(10)
    s.supplier_only = True
    s.seers_world = False
    assert plan_next(s, empty_memory(), lambda: 0).kind == 'blocked'
    s.stock = Record({'coins': 200, 'bronze axe': 1, 'small fishing net': 1})
    s.bank_stock = Record({})
    plan = supplier_production(s, empty_memory(), lambda: 0)
    assert plan is not None and plan.objective == 'economy'
    assert plan.output.count == 1000
    s.stock = Record({'coins': 200, 'bronze axe': 1})
    plan = supplier_production(s, empty_memory(), lambda: 0)
    assert plan is not None and plan.script in ['Woodcutter', 'FlaxAIO']
    assert plan.needs[0].item == ('Bronze axe' if plan.script == 'Woodcutter' else 'Coins')
    from bots.account_leveler.bot import AccountLeveler
    from rs2004.settings import settings_store
    bot = AccountLeveler()
    saved = {'objective': 'woodcutting', 'recent': ['gather-logs'], 'cooldowns': {'crowd:3200,3200,0': 1800000, 'market:440': 3600000, 'junk': 100}, 'deaths': 2}
    spy_on(settings_store, 'saved').mock_return_value(saved)
    bot._load()
    assert bot._session.memory.objective == 'woodcutting'
    assert bot._session.memory.deaths == 2
    assert bot._session.memory.cooldowns.get('crowd:3200,3200,0') >= 1800000
    assert bot._session.memory.cooldowns.get('market:440') >= 3600000
    assert bot._session.memory.cooldowns.get('junk') is None


def reserve_budget():
    from bots.account_leveler.rune_training import rune_reserve_order
    s = snapshot()
    s.stock['coins'] = 10000
    queued = Record({'needs': [Record({'item': 'Coins', 'count': 8000})]})
    order = rune_reserve_order(s, [queued], empty_memory().cooldowns)
    assert order is not None and order.budget <= 500 and order.reserve >= 9500
    s.stock['coins'] = 8000
    assert rune_reserve_order(s, [queued], empty_memory().cooldowns) is None
    s.stock['coins'] = 10000
    memory = empty_memory()
    memory.cooldowns['rune-reserves'] = 30000
    assert rune_reserve_order(s, [], memory.cooldowns) is None


def seller_lot():
    from bots.account_leveler.market_seller import MarketSeller
    from rs2004.market import build_catalog
    seller = MarketSeller()
    seller.lot = None
    seller.item_id = 440
    seller.quantity = 1000
    seller.supplier_only = False
    seller.refused = set()
    seller._cat = build_catalog([Record({'id': 440, 'name': 'Iron ore', 'stackable': False}), Record({'id': 441, 'name': 'Iron ore', 'stackable': True, 'note_of': 440})])
    spy_on(bank, 'is_open').mock_return_value(True)
    spy_on(bank, 'ready').mock_return_value(True)
    spy_on(trade, 'active').mock_return_value(False)
    lines = seller.dumpable([Record({'id': 440, 'count': 2100}), Record({'id': 995, 'count': 5000})])
    assert len(lines) == 1 and lines[0].id == 440 and lines[0].count == 1000
    spy_on(bank, 'is_open').mock_return_value(False)
    assert seller.dumpable([Record({'id': 441, 'count': 999})]) == []
    assert len(seller.dumpable([Record({'id': 441, 'count': 1000})])) == 1
    assert seller.dumpable([Record({'id': 436, 'count': 1000})]) == []


def banked_clue_eligibility():
    from bots.account_leveler.hard_clues import banked_clue_plan
    s = snapshot(10)
    s.stock['#3526'] = 1
    assert banked_clue_plan(s, empty_memory()) is None
    s.stock['#2677'] = 1
    plan = banked_clue_plan(s, empty_memory())
    assert plan.script == 'BankedClue' and plan.needs[0].id == 2677
    memory = empty_memory()
    memory.cooldowns['clue:2677'] = 30000
    assert banked_clue_plan(s, memory) is None


after_each(lambda: restore_all())


def gather_without_market():
    from bots.auto_gatherer import AutoGatherer, BOT
    from bots.account_leveler.planner import plan_next
    s = snapshot(30)
    s.supplier_only = True
    s.sell_surplus = False
    s.seers_world = False
    s.stock['bronze axe'] = 1
    s.stock['bronze pickaxe'] = 1
    s.stock['knife'] = 1
    s.stock['shrimps'] = 100
    decision = plan_next(s, empty_memory(), lambda: 0)
    expect(decision.kind).to_be('activity')
    expect(decision.plan.script == 'MarketSeller').to_be(False)
    expect(decision.plan.output).to_be_defined()
    expect(AutoGatherer.gatherer).to_be(True)
    expect(BOT.settings_schema['sell_surplus'].default).to_be(False)


test('AutoGatherer banks production without requiring World 1 or a market sale', gather_without_market)
test('60-70 methods retain shared quantities and banked bones', high_levels)
test('utility casts consume only affordable fuel and complete recipes', utility)
test('potion restocking counts doses and unfinished stock', potion_batches)
test('crowds require two sustained neighbors and exclude banks and other planes', crowd)
test('crowd cooldowns allow a different camp', crowd_rotation)
test('market lots quotes and resource reserves reject unsafe partials', market_rules)
test('banked clues train their requirements under the clue objective', clue_requirements)
test('completed Troll Stronghold reclaims the law talisman', law_recovery)
test('supplier mode and old state remain optional and restartable', supplier_and_old_state)
test('rune reserves leave queued preparation budgets untouched', reserve_budget)
test('surplus seller withdraws one exact lot and preserves resource reserves', seller_lot)
test('blocked banked clues allow ordinary training and eligible trails take priority', banked_clue_eligibility)



def exact_armour():
    from bots.account_leveler.equipment import ranged_armour
    s = snapshot(70)
    s.stock['#1135'] = 1
    s.stock['dragonhide body'] = 1
    kit = ranged_armour(s)
    assert not any([need.id == 2503 for need in kit])
    assert any([need.id == 1135 for need in kit])
    s.market_item = lambda need: need.id
    kit = ranged_armour(s)
    assert any([need.id == 2503 for need in kit])


def optional_alch():
    from bots.account_leveler.utility_magic import utility_magic_plan
    s = snapshot()
    s.stock['nature rune'] = 10
    s.stock['staff of fire'] = 1
    s.market_item = lambda need: need.id
    plan = utility_magic_plan(s, 'magic')
    assert plan.script == 'SeersMarket'
    assert plan.output.count > 0 and plan.output.count <= 10
    assert plan.settings.get('max_unit_price') > 0
    assert plan.settings.get('reserve') >= 10000


def optional_dependency():
    s = snapshot()
    s.stock['bronze pickaxe'] = 1
    s.market_item = lambda need: 440 if need.item == 'Iron ore' else None
    original = Record({'id': 'requested-smelt', 'label': 'Smelt', 'objective': 'smithing', 'script': 'SmelterBot',
                       'needs': [{'item': 'Iron ore', 'count': 27}], 'settings': {}})
    memory = empty_memory()
    decision = resolve_activity(s, original, memory, lambda: 0)
    assert decision.plan.script == 'SeersMarket' and decision.plan.output.count == 1000
    assert decision.queue[-1] is original
    s.market_item = lambda need: None
    decision = resolve_activity(s, original, memory, lambda: 0)
    assert decision.plan.script == 'Miner' and decision.plan.objective == 'smithing'
    assert decision.queue[-1] is original


def recovery_outcomes(success):
    import bots.account_leveler.recovery as recovery
    from bots.account_leveler.manifests import manifest_for
    from rs2004.activity import ScriptActivity
    state = Record({'held': False})
    spy_on(inventory, 'contains').mock_implementation(lambda name: state.held)
    def talk(*args):
        state.held = success
        return True
        yield
    spy_on(recovery, 'talk_strict').mock_implementation(talk)
    spy_on(execution, 'delay_until').mock_implementation(lambda predicate, *args: result(predicate()))
    runner = ScriptActivity(lambda message: None)
    yield from runner.start(manifest_for('ReclaimLawTalisman'), {})
    yield from runner.loop()
    assert runner.outcome is not None
    assert runner.outcome.kind == ('finished' if success else 'failed')
    assert ('Reclaimed' if success else 'did not return') in runner.outcome.reason


test('armour shopping never substitutes a different dragonhide ID', exact_armour)
test('optional market alchemy protects fuel and reserve budgets', optional_alch)
test('optional supplier dependencies return to local production after a miss', optional_dependency)
test_each([True, False])('Law talisman recovery requires actual receipt: %s', recovery_outcomes)


def potion_dependency():
    s = snapshot()
    s.stock['#101'] = 2
    need = Record({'item': 'Superantipoison(3)', 'id': 181, 'count': 3})
    plan = producer(s, 'hard-clues', need, empty_memory(), lambda: 0)
    assert plan.script == 'PotionMaker' and plan.output.id == 181
    assert plan.settings.get('output_count') == 3
    assert [entry.count for entry in plan.needs if entry.item == 'Irit leaf'] == [1]
    assert [entry.count for entry in plan.needs if entry.item == 'Unicorn horn dust'] == [3]
    s.levels['herblore'] = 47
    assert producer(s, 'hard-clues', need, empty_memory(), lambda: 0) is None
    plan = producer(s, 'herblore', Record({'item': 'Unicorn horn', 'count': 3}), empty_memory(), lambda: 0)
    assert plan is not None and 'Unicorn horn' in plan.settings.get('loot')
    assert plan.objective == 'herblore'


test('hard-clue potion dependencies credit unfinished stock and gather actual secondaries', potion_dependency)



def production_adapters():
    from bots.account_leveler.economy import processing_plans
    from bots.account_leveler.manifests import manifest_for
    s = snapshot(99)
    for plan in processing_plans(s):
        manifest = manifest_for(plan.script)
        for key, value in plan.settings.items():
            definition = manifest.settings_schema.get(key)
            assert definition is not None, plan.script + '.' + key
            if definition.options:
                for choice in value if isinstance(value, list) else [value]:
                    assert choice in definition.options, plan.script + '.' + key + ': ' + str(choice)


test('supplier production uses each child bot actual settings and metal names', production_adapters)


def arrow_production_stock():
    from bots.account_leveler.economy import processing_plans
    s = snapshot(99)
    s.supplier_only = True
    s.stock['steel arrowtips'] = 2001
    s.stock['headless arrow'] = 2000
    plans = processing_plans(s)
    assert not any([plan.output.item == 'Steel arrow' for plan in plans])
    s.stock['headless arrow'] = 2001
    plans = processing_plans(s)
    arrows = [plan for plan in plans if plan.output.item == 'Steel arrow']
    assert len(arrows) == 1 and arrows[0].script == 'BankFletcher'
    assert arrows[0].settings.get('product') == 'Steel arrows'
    assert not any([plan.output.item == 'Headless arrow' for plan in plans])
    s.levels['fletching'] = 29
    assert not any([plan.output.item == 'Steel arrow' for plan in processing_plans(s)])


test('supplier arrow assembly requires enough of both inputs and the actual fletching level', arrow_production_stock)


def flax_and_feathers():
    from bots.account_leveler.economy import feather_plan
    s = snapshot(1)
    s.levels['hitpoints'] = 10
    s.stock = {'coins': 200}
    flax = producer(s, 'economy', Record({'item': 'Flax', 'count': 1000}), empty_memory(), lambda: 0)
    assert flax.script == 'FlaxAIO' and flax.settings.get('spinning') is False
    assert flax.output.count == 1000
    s.stock = {}
    assert producer(s, 'economy', Record({'item': 'Flax', 'count': 1000}), empty_memory(), lambda: 0) is None
    feathers = feather_plan(s, empty_memory(), lambda: 0)
    assert feathers is not None and feathers.food is None
    assert not feathers.needs
    assert feathers.settings.get('food_withdraw') == 0
    assert feathers.settings.get('solve_clues') is False
    feathers = producer(s, 'economy', Record({'item': 'Feather', 'count': 1000}), empty_memory(), lambda: 0)
    assert feathers.output.item == 'Feather' and feathers.output.count == 1000


test('supplier flax preserves its fare and feather collection does not require advance food or purchases', flax_and_feathers)


def supplier_ammunition_camps():
    import bots.account_leveler.economy as economy
    import bots.account_leveler.combat as combat
    import bots.account_leveler.methods as methods
    patch(economy, 'processing_plans', lambda state: [])
    patch(methods, 'producer', lambda *args: None)
    calls = []
    def hunt(state, objective, memory, random, item=None, target=None):
        calls.append(target)
        if target != 'Guard':
            return None
        return Record({'id': 'guard-supply', 'script': 'AutoFighter', 'needs': [], 'settings': {}})
    patch(combat, 'combat_plan', hunt)
    state = snapshot(65)
    state.stock, state.bank_stock = {}, {}
    state.supplier_only = True
    plan = supplier_production(state, empty_memory(), lambda: 0)
    expect(plan.output.item).to_be('Steel arrow')
    expect(plan.output.count).to_be(2001)
    expect(plan.settings['bury_bones']).to_be(False)
    expect('Chicken' in calls or 'Cow' in calls).to_be(False)
    expect('Fire giant' in calls).to_be(True)
    calls.clear()
    state.sell_surplus = False
    expect(supplier_production(state, empty_memory(), lambda: 0)).to_be_null()
    expect('Guard' in calls or 'Fire giant' in calls).to_be(False)


test('supplier combat keeps an arrow reserve and excludes beginner camps and bank-only ammunition hunting', supplier_ammunition_camps)


def secondary_food():
    from bots.account_leveler.manifests import manifest_for
    from rs2004.activity import ScriptActivity
    spy_on(game, 'ingame').mock_return_value(True)
    spy_on(game, 'tile').mock_return_value(Tile(3093, 3243, 0))
    spy_on(execution, 'delay_until').mock_implementation(lambda predicate, *args: result(predicate()))
    runner = ScriptActivity(lambda message: None)
    yield from runner.start(manifest_for('HerbloreSecondaries'), {'secondary': 'Snape grass', 'food': 'Shark', 'food_withdraw': 6})
    assert runner.outcome is None
    assert runner.child.food_name == 'Shark' and runner.child.food_want == 6
    runner.stop()


test('delegated secondaries use the actual prepared food rather than the standalone default', secondary_food)

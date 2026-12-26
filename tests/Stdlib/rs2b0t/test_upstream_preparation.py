"""Regression outcomes for rs2b0t review 8b7db422..95175bcc (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record as Value
from rs2004.quests.engine.types import QuestModule, QuestSnapshot
from rs2004.quests.engine.preparation_policy import quest_preparation_request, quest_food_request
from rs2004.quests.data import quest_record
from rs2004.quests.engine.recovery import QuestBankReset
from rs2004.quests.types import QuestRecord, QuestRequirements, QuestItem, SkillReq
from bots.account_leveler.record import Record
from bots.account_leveler.planner import enabled_skills, empty_memory
from bots.aioquester.preparation import plan_preparation
from bots.aioquester.partnerships import PartnerCoordinator
from bots.aioquester.quest_selection import plan_quest_selection
from bots.superheater import wants_goldsmith_gauntlets
from bots.dragonfireshield.logic import decide


def snapshot():
    return Record({'levels': {skill: 40 for skill in enabled_skills}, 'stock': {'coins': 100000}, 'bank_ready': True, 'quests': {'Druidic Ritual': True, 'Rune Mysteries Quest': True}, 'target': 99, 'wilderness': False, 'now': 1000})


def policy_outcomes():
    module = QuestModule(record=quest_record('squire'))
    request = quest_preparation_request(module, 'Trout', 'not_started', {})
    expect({s.skill: s.level for s in request.skills}).to_equal({'mining': 15, 'cooking': 10, 'smithing': 15})
    expect(request.items).to_be(None)
    banked = quest_preparation_request(module, 'Trout', 'not_started', {'iron bar': 2})
    expect({s.skill: s.level for s in banked.skills}).to_equal({'mining': 10, 'cooking': 10})
    expect(quest_preparation_request(module, 'Trout', 'unknown')).to_be(None)
    module.record.id = 'crest'
    expect(quest_food_request(module, 'Tuna').item).to_be('Lobster')
    module.record.id = 'waterfall'
    expect(quest_food_request(module, 'Trout')).to_be(None)
    module.record.id = 'desertrescue'
    expect(quest_preparation_request(module, 'Trout', 'in_progress')).to_be(None)


test('preparation uses bank stock and keeps quest materials out of food', policy_outcomes)


def death_plateau_preparation():
    module = QuestModule(record=QuestRecord(id='death'))
    request = quest_preparation_request(module, 'Trout', 'not_started', {})
    expect([(r.item, r.count) for r in request.items]).to_equal([('Bread', 10), ('Trout', 10)])
    expect(request.skills).to_be(None)


test('Death Plateau leaves iron bar acquisition to the quest', death_plateau_preparation)


def planning_outcomes():
    s = snapshot()
    request = Value({'skills': [Value({'skill': 'runecraft', 'level': 50})]})
    s.quests['Rune Mysteries Quest'] = False
    blocked = plan_preparation(s, request, empty_memory(), lambda: 0)
    expect(blocked.kind).to_be('blocked')
    expect(blocked.reason).to_contain('Rune Mysteries')
    s.bank_ready = False
    expect(plan_preparation(s, request, empty_memory()).kind).to_be('refresh')
    s = snapshot()
    s.stock['cake'] = 8
    ready = plan_preparation(s, Value({'items': [Value({'item': 'Cake', 'count': 8})]}), empty_memory())
    expect(ready.kind).to_be('complete')
    s.stock['cake'] = 0
    cakes = plan_preparation(s, Value({'food': Value({'item': 'Cake', 'count': 8})}), empty_memory(), lambda: 0)
    expect(cakes.kind).to_be('activity')
    expect(cakes.plan.script).to_be('QuestCakeSupply')
    expect(cakes.plan.quest).to_be(None)


test('preparation refuses recursive quests and selects a cake supply activity', planning_outcomes)


def peer(name, gang):
    return {'name': name, 'world': '1', 'gang': gang, 'quests': {'blackarmgang': {'eligible': True, 'stage': 8 if gang == 'phoenix' else 21, 'has_key': False}}, 'active_quest': 'blackarmgang', 'available': True, 'trade_active': False}


def pairing():
    a = PartnerCoordinator('a', started_at=1)
    b = PartnerCoordinator('b', started_at=2)
    first = a.update(peer('Alice', 'phoenix'), 100)
    b.receive(first, 100)
    a.receive(b.update(peer('Bob', 'blackarm'), 100), 100)
    b.receive(a.update(peer('Alice', 'phoenix'), 200), 200)
    a.receive(b.update(peer('Bob', 'blackarm'), 200), 200)
    expect(a.update(peer('Alice', 'phoenix'), 300)['claims']['blackarmgang']).to_be('b')
    expect(a.partner('blackarmgang')).to_be('Bob')
    expect(a.has_live_partner('blackarmgang', 300)).to_be(True)
    expect(a.has_live_partner('blackarmgang', 16000)).to_be(False)
    a.update(peer('Alice', 'phoenix'), 16000)
    expect(a.partner('blackarmgang')).to_be('')
    a.receive({'session': 'broken'}, 16000)
    other_world = peer('Bob', 'blackarm')
    other_world['world'] = '2'
    a.receive(b.update(other_world, 17000), 17000)
    a.update(peer('Alice', 'phoenix'), 17000)
    expect(a.partner('blackarmgang')).to_be('')


test('pairing requires mutual claims, the same world, and fresh heartbeats', pairing)


def busy_named_partner():
    a = PartnerCoordinator('a', {'blackarmgang': 'Bob'}, 1)
    b = PartnerCoordinator('b', {'blackarmgang': 'Alice'}, 2)
    ours = peer('Alice', 'phoenix')
    theirs = peer('Bob', 'blackarm')
    theirs['active_quest'] = 'hunt'
    theirs['quests']['blackarmgang'].update({'eligible': False, 'queued': True, 'stage': None})
    theirs['activity_key'] = 'hunt:walk:1'
    a.update(ours, 0)
    a.receive(b.update(theirs, 0), 0)
    a.update(ours, 0)
    assert not a.has_live_partner('blackarmgang', 0), 'busy peer must not be automatically paired'
    assert a.waiting_peer('blackarmgang', 0)['name'] == 'Bob', 'named busy peer should be observed'
    before = a.progress_key('blackarmgang', 0)
    a.receive(b.update(theirs, 1000), 1000)
    assert a.progress_key('blackarmgang', 1000) == before, 'heartbeat alone is not progress'
    theirs['activity_key'] = 'hunt:walk:2'
    a.receive(b.update(theirs, 2000), 2000)
    assert a.progress_key('blackarmgang', 2000) != before
    assert a.waiting_peer('blackarmgang', 17001) is None, 'stale peer must expire'
    for key, changed in [('available', False), ('world', '2'), ('gang', 'phoenix'), ('active_quest', 'blackarmgang')]:
        altered = {_k: _v for _k, _v in theirs.items()}
        altered[key] = changed
        a.receive(b.update(altered, 3000), 3000)
        assert a.waiting_peer('blackarmgang', 3000) is None, 'invalid peer field: ' + key
    for field, value in [('queued', False), ('stage', 30)]:
        altered = {_k: _v for _k, _v in theirs.items()}
        altered['quests'] = {'blackarmgang': {_k: _v for _k, _v in theirs['quests']['blackarmgang'].items()}}
        altered['quests']['blackarmgang'][field] = value
        a.receive(b.update(altered, 4000), 4000)
        assert a.waiting_peer('blackarmgang', 4000) is None, 'invalid queued state: ' + field
    b.overrides['blackarmgang'] = 'Someone else'
    a.receive(b.update(theirs, 5000), 5000)
    assert a.waiting_peer('blackarmgang', 5000) is None
    automatic = PartnerCoordinator('automatic')
    automatic.update(ours, 5000)
    automatic.receive(b.update(theirs, 5000), 5000)
    automatic.update(ours, 5000)
    assert automatic.waiting_peer('blackarmgang', 5000) is None


test('a named queued peer can make real progress on another quest without changing automatic pairing', busy_named_partner)


class ResetPort:
    def __init__(self):
        self.pack = [Value({'id': 42, 'name': 'Quest item', 'count': 1})]
        self.worn = [Value({'id': 43, 'name': 'Weapon', 'count': 1})]
        self.stock = {}
        self.reject = False

    def inventory(self):
        return self.pack

    def equipment(self):
        return self.worn

    def tile(self):
        return Tile(3093, 3243, 0)

    def in_combat(self):
        return False

    def open_bank(self, module, log):
        yield from ()
        return True

    def close_bank(self):
        yield from ()
        return True

    def bank_inventory(self):
        yield from ()
        return self.pack

    def deposit_all(self):
        for item in self.pack:
            self.stock[item.id] = self.stock.get(item.id, 0) + item.count
        self.pack = []
        yield from ()

    def unequip(self, id):
        self.pack += self.worn
        self.worn = []
        yield from ()
        return True

    def withdraw(self, id, qty):
        yield from ()
        if self.reject or self.stock.get(id, 0) < qty:
            return False
        self.stock[id] -= qty
        self.pack.append(Value({'id': id, 'name': 'Restored', 'count': qty}))
        return True

    def equip(self, id, qty=1, worn_id=None):
        self.worn = [item for item in self.pack if item.id == id]
        self.pack = [item for item in self.pack if item.id != id]
        yield from ()
        return True


def restoration():
    port = ResetPort()
    reset = QuestBankReset(port=port)
    module = QuestModule(record=QuestRecord(id='imp', items=[QuestItem('Quest item')]))
    expect(run_wait(reset.prepare(module, QuestSnapshot(), lambda text: None))).to_be(True)
    expect(reset.pending).to_be(True)
    expect(port.pack).to_equal([])
    expect(port.worn).to_equal([])
    port.reject = True
    expect(run_wait(reset.restore(lambda text: None))).to_be(False)
    expect(reset.pending).to_be(True)
    port.reject = False
    expect(run_wait(reset.restore(lambda text: None))).to_be(True)
    expect([item.id for item in port.pack]).to_equal([42])
    expect([item.id for item in port.worn]).to_equal([43])
    expect(reset.pending).to_be(False)
    port.pack = [Value({'id': 431, 'count': 1})]
    expect(run_wait(reset.prepare(module, QuestSnapshot(), lambda text: None))).to_be(False)
    expect(reset.pending).to_be(False)


test('bank reset preserves a retryable snapshot until both inventory and equipment are restored', restoration)


def selection_and_bots():
    prerequisite = QuestRecord(id='first', quest_points=2)
    target = QuestRecord(id='second', requirements=QuestRequirements(quests=['first']))
    expect(plan_quest_selection(set(['second']), set(), [prerequisite, target], set(), 0)).to_equal(set(['first', 'second']))
    expect(plan_quest_selection(set(['second']), set(['first']), [prerequisite, target], set(), 0)).to_equal(set(['second']))
    expect(wants_goldsmith_gauntlets(' Gold ', True)).to_be(True)
    expect(wants_goldsmith_gauntlets('Iron', True)).to_be(False)
    expect(wants_goldsmith_gauntlets('Gold', False)).to_be(False)
    p = Value({'at_stand': True, 'trip_active': False, 'full': True})
    expect(decide(p)).to_be('bank')


test('quest selection respects exclusions and gold gauntlets apply only to gold', selection_and_bots)


def glass_and_prayer_supplies():
    from bots.aioquester.supply_producers import quest_supply_producer
    from bots.aioquester.preparation_runtime import GameEnvironment
    from bots.aioquester.decant_prayer import decant_prayer_plan
    s = snapshot()
    memory = empty_memory()
    for name, ingredients in [('Unpowered orb', ['Glassblowing pipe', 'Molten glass']), ('Molten glass', ['Bucket of sand', 'Soda ash']), ('Soda ash', ['Seaweed'])]:
        plan = quest_supply_producer(s, Record({'item': name, 'count': 2}), memory, lambda: 0)
        expect(plan.script).to_be('QuestGlassSupply')
        expect([entry.item for entry in plan.needs]).to_equal(ingredients)
        expect(plan.output.count).to_be(1)
        expect(GameEnvironment(lambda message: None).meta(plan.script).name).to_be(plan.script)
    for name in ['Lockpick', 'Spade', 'Bucket of sand', 'Glassblowing pipe', 'Gold ore', 'Gold bar', 'Snape grass']:
        plan = quest_supply_producer(s, Record({'item': name, 'count': 2}), memory, lambda: 0)
        expect(plan.output.item).to_be(name)
        expect(plan.output.count).to_be(2)
    s.stock['prayer potion(1)'] = 2
    s.stock['prayer potion(2)'] = 3
    need = Record({'item': 'Prayer potion(4)', 'count': 1})
    plan = decant_prayer_plan(s, need, [Record({'item': 'Prayer potion(2)', 'count': 2})])
    expect([(entry.item, entry.carry) for entry in plan.needs]).to_equal([('Prayer potion(1)', 2), ('Prayer potion(2)', 1)])
    s.stock = Record({'coins': 100000})
    plan = decant_prayer_plan(s, need, [])
    expect([(entry.item, entry.count, entry.carry) for entry in plan.needs]).to_equal([('Prayer potion(3)', 2, 2)])
    expect(GameEnvironment(lambda message: None).meta(plan.script).name).to_be('QuestDecantPrayer')
    s.stock['#99'] = 1
    brew = quest_supply_producer(s, Record({'item': 'Prayer potion(3)', 'count': 2}), memory, lambda: 0)
    expect([(entry.item, entry.count) for entry in brew.needs]).to_equal([('Ranarr weed', 1), ('Vial of water', 1), ('Unfinished potion', 1), ('Snape grass', 2)])


test('quest preparation makes glass, sources ground supplies and reserves partial prayer doses', glass_and_prayer_supplies)


def empty_vial_fallback():
    s = snapshot()
    s.unavailable_items = ['vial of water']
    request = Value({'items': [Value({'item': 'Vial of water', 'count': 3})]})
    decision = plan_preparation(s, request, empty_memory(), lambda: 0)
    expect(decision.kind).to_be('activity')
    expect(decision.plan.id).to_be('quest-empty-vials')
    expect(decision.plan.output.count).to_be(3)
    s.stock['vial'] = 3
    decision = plan_preparation(s, request, empty_memory(), lambda: 0)
    expect(decision.plan.id).to_be('quest-supplies')
    expect(decision.plan.needs[0].item).to_be('Vial of water')


test('out-of-stock filled vials use free Entrana vials and existing empties before shopping', empty_vial_fallback)


def tamayu_owned_market_spear():
    from bots.aioquester.tamayu_market import TamayuSpearMarket
    from rs2004 import execution
    spy_on(game, 'world', lambda: 2)
    market = TamayuSpearMarket(lambda message: None)
    expect(market.offer()).to_be_null()
    spy_on(game, 'world', lambda: 1)
    expect(market.offer().kind).to_be('custom')
    spy_on(bank, 'open_nearest', lambda: instant_until(lambda: True))
    spy_on(bank, 'close', lambda: instant_until(lambda: True))
    spy_on(inventory, 'count_by_id', lambda item_id: 1 if item_id == 3171 else 0)
    spy_on(equipment, 'contains', lambda name: False)
    bought = yield from market.buy()
    expect(bought).to_be(True)
    expect(market.offer()).to_be_null()


test('Tamayu market tries World 1 once and accepts an owned karambwan-poisoned spear', tamayu_owned_market_spear)

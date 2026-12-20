"""Ported from rs2b0t's src/bot/../../test/scripts/accountLevelerMarket.test.ts (MIT, see thirdparty/rs2b0t)."""
from bots.account_leveler.record import Record
from rs2004.market.catalog import reset_live_catalog
from rs2004.events import events, Event
from bots.account_leveler.market import SeersAxeBuyer
from bots.account_leveler.market_supply import MarketBuyer


def immediate(value=True):
    return value
    yield


def clue_market_receipts():
    import bots.cluesolver.market as market
    from rs2004.market import build_catalog
    state = Record({'world': 1, 'stock': 0, 'coins': 10000, 'notes': 0, 'carried_coins': 0, 'purchases': 0, 'fill': True})
    logs = []
    item_id, note_id, clue_id = 385, 386, 2677
    need = Record({'choices': [item_id], 'target': 15})
    cat = build_catalog([Record({'id': item_id, 'name': 'Shark', 'cost': 1, 'certlink': -1, 'certtemplate': -1}),
                         Record({'id': note_id, 'name': 'Shark', 'cost': 1, 'certlink': item_id, 'certtemplate': 799})])
    spy_on(market, 'live_catalog', lambda: cat)
    spy_on(market, 'requirements', lambda *args: [need])
    spy_on(game, 'world', lambda: state.world)
    spy_on(event_signal, 'pending', lambda: False)
    spy_on(bank, 'wait_ready', lambda: immediate())
    spy_on(bank, 'backpack_ready', lambda **kwargs: immediate())
    spy_on(bank, 'open_nearest', lambda: immediate())
    spy_on(bank, 'close', lambda: immediate())
    spy_on(bank, 'items', lambda: [Record({'id': item_id, 'count': state.stock, 'noted': False})])
    spy_on(equipment, 'items', lambda: [])
    spy_on(inventory, 'items', lambda: [])
    spy_on(inventory, 'count_by_id', lambda id: 1 if id == clue_id else (state.notes if id == note_id else 0))
    spy_on(inventory, 'free', lambda: 26)
    spy_on(inventory, 'count', lambda name: state.carried_coins if name == 'Coins' else 0)
    spy_on(bank, 'count', lambda name: state.coins if name == 'Coins' else 0)
    spy_on(bank, 'count_by_id', lambda id: state.stock if id == item_id else 0)
    spy_on(bank, 'deposit_all_matching', lambda predicate: immediate())
    spy_on(execution, 'delay_until', lambda predicate, *args: immediate(predicate()))
    def fund(name, count):
        state.coins -= count
        state.carried_coins += count
        return True
        yield
    def purchase(request):
        state.purchases += 1
        assert request.exact_quantity and request.quantity == 15
        if state.fill:
            state.notes += request.quantity
        return state.fill
        yield
    def deposit(id, count):
        assert id == note_id
        state.notes -= count
        state.stock += count
        return True
        yield
    spy_on(bank, 'withdraw_x', fund)
    spy_on(bank, 'deposit_x_by_id', deposit)
    spy_on(MarketBuyer, 'buy', purchase)
    task = market.ClueMarket('Lobster', 8, logs.append)
    state.world = 2
    prepared = yield from task.prepare(clue_id)
    assert prepared is True, str(logs)
    assert state.purchases == 0
    state.world = 1
    prepared = yield from task.prepare(clue_id)
    assert prepared is True, str(logs)
    assert state.stock == 15 and state.notes == 0 and state.purchases == 1
    state.stock = 0
    state.fill = False
    prepared = yield from task.prepare(clue_id)
    assert prepared is False, str(logs)
    assert task.validate() and task.incident['status'] == 'open'
    attempts = state.purchases
    prepared = yield from task.prepare(clue_id)
    assert prepared is False, str(logs)
    assert state.purchases == attempts
    task.retry_at = 0
    state.stock = 15
    prepared = yield from task.prepare(clue_id)
    assert prepared is True, str(logs)
    assert task.incident is None
    assert len([line for line in logs if line.startswith('[clue-incident]')]) == 2
    from bots.greendragon import market_supply as hunt
    spy_on(hunt, 'live_catalog', lambda: cat)
    choices = [Record({'id': item_id, 'name': 'Shark'})]
    state.stock, state.notes = 0, 1
    stocked = yield from hunt.buy_missing(choices, 1, logs.append)
    assert stocked and state.stock == 1 and state.notes == 0
    state.stock, state.notes, state.fill = 0, 0, True
    stocked = yield from hunt.buy_missing(choices, 15, logs.append)
    assert stocked and state.stock == 15 and state.notes == 0
    state.stock, state.world = 0, 2
    attempts = state.purchases
    stocked = yield from hunt.buy_missing(choices, 15, logs.append)
    assert not stocked and state.purchases == attempts


test('clue shopping stays on its world, verifies noted receipts and backs off until supplies recover', clue_market_receipts)

def _fn1(*_args, **_kwargs):
    restore_all()
    reset_live_catalog()
after_each(_fn1)

def scenario():
    state = Record({'stage': 'none', 'coins': 30000, 'axes': 0, 'chats': [], 'price': 18000, 'partner': 'seers market', 'seller': 'seers market', 'response': '1 x Rune axe = 18,000gp (18,000ea). Trade me.', 'theirs': [Record({'id': 1360, 'name': 'Rune axe', 'count': 1})], 'mine': [], 'confirm_theirs': None, 'confirm_mine': None, 'available': True, 'open': True, 'complete': True, 'accepts': 0, 'offers': [], 'walks': 0, 'messages': 0, 'delays': 0})
    spy_on(game, 'scene_ready').mock_return_value(True)
    spy_on(game, 'in_combat').mock_return_value(False)
    spy_on(game, 'tile').mock_return_value(Tile(2725, 3491, 0))
    spy_on(event_signal, 'pending').mock_return_value(False)
    spy_on(inventory, 'free').mock_return_value(4)
    spy_on(inventory, 'count_by_id').mock_implementation(lambda id: (state.coins if id == 995 else (state.axes if id == 1360 else 0)))
    spy_on(players, 'query').mock_implementation(lambda: MarketPlayers(state))
    spy_on(reader, 'obj_catalog').mock_return_value([Record({'id': 1359, 'name': 'Rune axe', 'cost': 12800, 'stackable': False, 'members': False, 'equippable': True, 'certlink': -1, 'certtemplate': -1}), Record({'id': 1360, 'name': 'Rune axe', 'cost': 12800, 'stackable': True, 'members': False, 'equippable': False, 'certlink': 1359, 'certtemplate': 799})])

    def _fn2(*_args, **_kwargs):
        state.messages += 1
        if state.response:
            _emit_quote(state)
        return None
    spy_on(chat, 'say').mock_implementation(_fn2)

    def _fn3(*_args, **_kwargs):
        state.walks += 1
        return True
        if False:
            yield
    spy_on(traversal, 'walk_resilient').mock_implementation(_fn3)

    def _fn4(*_args, **_kwargs):
        state.delays += 1
        if False:
            yield
    spy_on(execution, 'delay').mock_implementation(_fn4)

    def _fn5(condition, *_args, **_kwargs):
        return condition()
        if False:
            yield
    spy_on(execution, 'delay_until').mock_implementation(_fn5)
    spy_on(trade, 'active').mock_implementation(lambda: state.stage != 'none')
    spy_on(trade, 'on_offer_screen').mock_implementation(lambda: state.stage == 'offer')
    spy_on(trade, 'on_confirm_screen').mock_implementation(lambda: state.stage == 'confirm')
    spy_on(trade, 'partner').mock_implementation(lambda: state.confirm_partner if state.stage == 'confirm' else state.partner)
    spy_on(trade, 'my_offer').mock_implementation(lambda: (state.confirm_mine if state.stage == 'confirm' and state.confirm_mine is not None else state.mine))
    spy_on(trade, 'their_offer').mock_implementation(lambda: (state.confirm_theirs if state.stage == 'confirm' and state.confirm_theirs is not None else state.theirs))
    spy_on(trade, 'confirm_ready').mock_return_value(True)

    def _fn6(*_args, **_kwargs):
        if state.open:
            state.stage = 'offer'
        return True
    spy_on(trade, 'request').mock_implementation(_fn6)

    def _fn7(_item, count, *_args, **_kwargs):
        state.offers.append(count)
        state.mine = [Record({'id': 995, 'name': 'Coins', 'count': count})]
        return True
        if False:
            yield
    spy_on(trade, 'offer').mock_implementation(_fn7)

    def _fn8():
        state.accepts += 1
        if state.stage == 'offer':
            state.stage = 'confirm'
        elif state.complete:
            state.stage = 'none'
            state.coins -= state.price
            state.axes += 1
        return True
    spy_on(trade, 'accept').mock_implementation(_fn8)

    def _fn9():
        state.stage = 'none'
        return True
        yield
    spy_on(trade, 'decline').mock_implementation(_fn9)
    return Record({'state': state, 'buyer': SeersAxeBuyer(), 'buy': Record({'item': 'Rune axe', 'max_price': 20000, 'world': 1})})

class MarketPlayers:

    def __init__(self, state):
        self.state = state

    def name(self, value):
        return self

    def within(self, value):
        return self

    def first(self):
        return self.state.available

def resolved_wait(value):
    if False:
        yield
    return value

def _emit_quote(state):
    message = Event({'type': 'public', 'username': state.seller, 'text': state.response})
    for callback in events.subscribers('chat_message'):
        callback(message)



def generic_request():
    scene = scenario()
    scene.buyer = MarketBuyer()
    scene.buy = Record({'id': 1359, 'quantity': 1, 'budget': 20000, 'reserve': 200, 'world': 1})
    return scene


def valid_fill():
    scene = generic_request()
    messages = []
    scene.buy.log = messages.append
    ok = yield from scene.buyer.buy(scene.buy)
    assert messages and messages[0].startswith('Checking Seers supply'), str(messages)
    assert ok and scene.state.axes == 1 and scene.state.coins == 12000
    assert scene.state.accepts == 2


def refuse(change):
    scene = generic_request()
    state = scene.state
    if change == 'partner':
        state.partner = 'foreign'
    elif change == 'foreign quote':
        state.seller = 'foreign'
    elif change == 'budget':
        scene.buy.budget = 17000
    elif change == 'reserve':
        state.coins = 18100
    elif change == 'missing':
        state.available = False
    elif change == 'world':
        scene.buy.world = 0
    elif change == 'confirm':
        state.confirm_theirs = [Record({'id': 1351, 'count': 1})]
    elif change == 'confirm partner':
        state.confirm_partner = 'foreign'
    elif change == 'coins':
        state.confirm_mine = [Record({'id': 995, 'count': 17999})]
    elif change == 'extra':
        state.theirs.append(Record({'id': 1351, 'count': 1}))
    elif change == 'no receipt':
        state.complete = False
    elif change == 'stale':
        state.response = ''
    ok = yield from scene.buyer.buy(scene.buy)
    assert not ok and state.coins == (18100 if change == 'reserve' else 30000)
    assert state.stage == 'none'
    assert state.delays <= 540


test('general supply buyer verifies both screens and exact received goods', valid_fill)
test_each(['partner', 'foreign quote', 'budget', 'reserve', 'missing', 'world', 'confirm', 'confirm partner', 'coins', 'extra', 'no receipt', 'stale'])('general supply rejection keeps funds: %s', refuse)



def prepared_quote(wrong_customer=False):
    scene = generic_request()
    state = scene.state
    state.response = '1 x Rune axe = 18,000gp (18,000ea). Give me a moment. '
    spy_on(game, 'my_name').mock_return_value('buyer')
    def tick(*args):
        state.delays += 1
        if state.delays == 1:
            state.response = 'Got your Rune axe. Trade me, ' + ('foreign' if wrong_customer else 'buyer') + '.'
            _emit_quote(state)
        yield
    spy_on(execution, 'delay').mock_implementation(tick)
    ok = yield from scene.buyer.buy(scene.buy)
    assert ok == (not wrong_customer)
    assert state.axes == (0 if wrong_customer else 1)
    assert state.messages == 1


test_each([False, True])('prepared quote requires the matching customer readiness acknowledgement: %s', prepared_quote)

"""Ported from rs2b0t's src/bot/../../test/scripts/accountLevelerMarket.test.ts (MIT, see thirdparty/rs2b0t)."""
from bots.account_leveler.record import Record
from rs2004.market.catalog import reset_live_catalog
from rs2004.events import events, Event
from bots.account_leveler.market import SeersAxeBuyer
from bots.account_leveler.market_supply import MarketBuyer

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

import bots.mule_trader as mule
from rs2004.settings import apply_schema


def result(value):
    return value
    yield


def started(values):
    bot = mule.MuleTrader()
    bot.settings = SettingsBag(values)
    expect(apply_schema(bot.settings, mule.SETTINGS)).to_equal([])
    spy_on(bot, 'log')
    spy_on(game, 'ingame', returns=True)
    spy_on(execution, 'delay_until', impl=instant_until)
    spy_on(execution, 'delay_ticks', impl=instant_ticks)
    run_wait(bot.on_start())
    return bot


def configured(values, expected):
    bot = started(values)
    expect(bot.target_items).to_equal(expected)
    expect(bot.on_progress_report()['Items']).to_be(', '.join(expected))


test_each([
    [{}, ['Rune essence']],
    [{'target_item': 'Coal'}, ['Coal']],
    [{'target_item': 'Coal', 'target_items': []}, ['Coal']],
    [{'target_item': 'Coal', 'target_items': [' Iron ore ', '', 'iron ORE', '  ', 'Rune essence']}, ['Iron ore', 'Rune essence']],
    [{'target_items': 'Coal, Iron ore'}, ['Coal', 'Iron ore']],
    [{'target_item': ''}, []],
])('item configuration preserves legacy settings and normalizes item lists: %p', configured)


def bank_scene(names, stock):
    bot = started({'target_items': names})
    pack = {}
    deliveries = []
    mode = {'noted': False}
    spy_on(bank, 'is_open', returns=True)
    spy_on(bank, 'count', impl=lambda name: stock.get(name.lower(), 0))
    spy_on(inventory, 'used', impl=lambda: len(pack))
    spy_on(inventory, 'is_full', impl=lambda: len(pack) >= 28)
    spy_on(inventory, 'contains', impl=lambda name: pack.get(name.lower(), 0) > 0)

    def note_mode(on):
        mode['noted'] = on
        return result(True)

    def withdraw(name):
        expect(mode['noted']).to_be(True)
        key = name.lower()
        pack[key] = stock[key]
        stock[key] = 0
        return result(True)

    def deliver():
        deliveries.append({name: count for name, count in pack.items()})
        pack.clear()
        return result(True)

    spy_on(bank, 'set_note_mode', impl=note_mode)
    spy_on(bank, 'withdraw_load', impl=withdraw)
    spy_on(bot, 'trade_to_player', impl=deliver)
    return bot, deliveries


def missing_stock():
    stock = {'coal': 500, 'iron ore': 100, 'coins': 1000}
    bot, deliveries = bank_scene(['Rune essence', 'Coal', 'Iron ore'], stock)
    run_wait(bot.loop())
    expect(deliveries).to_equal([{'coal': 500, 'iron ore': 100}])
    expect(stock['coins']).to_be(1000)
    expect(lambda: run_wait(bot.loop())).to_throw('No items left')
    expect(len(deliveries)).to_be(1)


test('missing first item does not block other items, and unrelated stock does not prevent exhaustion', missing_stock)


def multiple_batches():
    names = ['Item ' + str(i) for i in range(30)]
    stock = {name.lower(): 50 for name in names}
    bot, deliveries = bank_scene(names, stock)
    run_wait(bot.loop())
    expect(deliveries).to_equal([{name.lower(): 50 for name in names[:28]}])
    run_wait(bot.loop())
    expect(deliveries[1]).to_equal({name.lower(): 50 for name in names[28:]})
    expect(lambda: run_wait(bot.loop())).to_throw('No items left')
    expect(len(deliveries)).to_be(2)


test('lists larger than a backpack are delivered over successive bank trips', multiple_batches)


def empty_names():
    bot = started({'target_items': ['', '  ']})
    opened = spy_on(bank, 'is_open', returns=True)
    run_wait(bot.loop())
    expect(opened.calls).to_equal([])


test('a list of blank names does not bank or trade the legacy default', empty_names)


def offer_items():
    bot = started({'target_items': ['Coal', 'Missing', 'Iron ore'], 'target_player': 'My mule'})
    counts = {'coal': 500, 'iron ore': 100, 'coins': 1000}
    screen = {'value': 'closed'}
    offered = []
    spy_on(bank, 'is_open', returns=False)
    spy_on(players, 'query', returns=Fake(name=lambda name: Fake(nearest=lambda: Fake(name=name))))
    spy_on(inventory, 'count', impl=lambda name: counts.get(name.lower(), 0))
    spy_on(trade, 'active', impl=lambda: screen['value'] != 'closed')
    spy_on(trade, 'on_offer_screen', impl=lambda: screen['value'] == 'offer')
    spy_on(trade, 'on_confirm_screen', impl=lambda: screen['value'] == 'confirm')

    def request(name):
        expect(name).to_be('My mule')
        screen['value'] = 'offer'
        return True

    def offer(name):
        offered.append(name)
        return True

    def accept():
        expect(offered).to_equal(['Coal', 'Iron ore'])
        screen['value'] = 'confirm' if screen['value'] == 'offer' else 'closed'
        return True

    spy_on(trade, 'request', impl=request)
    spy_on(trade, 'offer_all', impl=offer)
    accepted = spy_on(trade, 'accept', impl=accept)
    spy_on(execution, 'note_progress')
    run_wait(bot.trade_to_player())
    expect(accepted.calls).to_equal([(), ()])
    expect(bot.trades).to_be(1)


test('all held configured items are offered before accepting, without offering unrelated items', offer_items)

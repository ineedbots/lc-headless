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
    ids = {name: 100 + index for index, name in enumerate(stock)}
    spy_on(bank, 'is_open', returns=True)
    spy_on(bank, 'count', impl=lambda name: stock.get(name.lower(), 0))
    spy_on(bank, 'items', impl=lambda: [Fake(id=ids[name], name=name, count=count) for name, count in stock.items() if count > 0])
    spy_on(mule, 'live_catalog', returns=Fake(noted_of={id: id + 10000 for id in ids.values()}))
    spy_on(inventory, 'used', impl=lambda: len(pack))
    spy_on(inventory, 'is_full', impl=lambda: len(pack) >= 28)
    spy_on(inventory, 'contains', impl=lambda name: pack.get(name.lower(), 0) > 0)

    def withdraw(id, count, lands_as_id=None):
        expect(lands_as_id).to_be(id + 10000)
        key = [name for name, item_id in ids.items() if item_id == id][0]
        pack[key] = stock[key]
        stock[key] = 0
        return result(True)

    def deliver():
        deliveries.append({name: count for name, count in pack.items()})
        pack.clear()
        return result(True)

    spy_on(bank, 'withdraw_x_by_id', impl=withdraw)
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


def offer_items(confirmed):
    key = 'Half of a key'
    spy_on(reader, 'obj_catalog', returns=[
        Fake(name=key, id=985, note_of=None), Fake(name=key, id=986, note_of=985),
        Fake(name=key, id=987, note_of=None), Fake(name=key, id=988, note_of=987),
    ])
    bot = started({'target_items': ['Coal', 'Missing', 'Iron ore', 'half of a key (985)', 'Half of a key (987)'], 'target_player': 'My mule'})
    counts = {'coal': 500, 'iron ore': 100, 'coins': 1000}
    screen = {'value': 'closed'}
    offered = []
    spy_on(bank, 'is_open', returns=False)
    spy_on(players, 'query', returns=Fake(name=lambda name: Fake(nearest=lambda: Fake(name=name))))
    spy_on(inventory, 'contains', impl=lambda name: counts.get(name.lower(), 0) > 0)
    spy_on(inventory, 'count_by_id', impl=lambda id: 1 if id in [986, 987] else 0)
    spy_on(trade, 'active', impl=lambda: screen['value'] != 'closed')
    spy_on(trade, 'on_offer_screen', impl=lambda: screen['value'] == 'offer')
    spy_on(trade, 'on_confirm_screen', impl=lambda: screen['value'] == 'confirm')

    def request(name):
        expect(name).to_be('My mule')
        screen['value'] = 'offer'
        return True

    def offer(name, pick=None):
        if pick is None:
            offered.append(name)
        else:
            expect(name).to_be(key)
            offered.append([id for id in [987, 986] if pick(Fake(id=id))])
        return True

    def accept():
        expect(offered).to_equal(['Coal', 'Iron ore', [986], [987]])
        if confirmed and screen['value'] == 'confirm':
            bot.on_server_message('Accepted trade.')
        screen['value'] = 'confirm' if screen['value'] == 'offer' else 'closed'
        return True

    spy_on(trade, 'request', impl=request)
    spy_on(trade, 'offer_all', impl=offer)
    accepted = spy_on(trade, 'accept', impl=accept)
    spy_on(execution, 'note_progress')
    run_wait(bot.trade_to_player())
    expect(accepted.calls).to_equal([(), ()])
    expect(bot.trades).to_be(1 if confirmed else 0)


test_each([[True], [False]])('offer all targets and count only server-confirmed trades: %p', offer_items)


def exhausted():
    bot, deliveries = bank_scene(['Coal'], {})
    stopped = spy_on(mule, 'stop_account')
    spy_on(execution, 'note_progress')
    expect(lambda: run_wait(bot.loop())).to_throw('No items left')
    expect(stopped.calls).to_equal([])
    bot.on_server_message('Accepted trade.')
    run_wait(bot.loop())
    expect(stopped.calls).to_equal([()])


test('empty stock logs out normally only after a confirmed trade', exhausted)


def bank_ids():
    key = 'Half of a key'
    spy_on(reader, 'obj_catalog', returns=[
        Fake(name=key, id=985, note_of=None), Fake(name=key, id=987, note_of=None),
        Fake(name='Potion (3)', id=42, note_of=None),
    ])
    bot, deliveries = bank_scene(['Half of a key (985)', 'Half of a key (987)', 'Potion (3)', 'Coins (985)'], {})
    stock = {987: 5}
    spy_on(bank, 'count_by_id', impl=lambda id: stock.get(id, 0))
    spy_on(bank, 'items', impl=lambda: [Fake(id=id, name=key, count=count) for id, count in stock.items()])
    spy_on(inventory, 'count_by_id', returns=0)
    withdrawn = spy_on(bank, 'withdraw_x_by_id', impl=lambda id, count, lands_as_id=None: result(True))
    run_wait(bot.loop())
    expect(withdrawn.calls).to_equal([(987, 5, 987)])
    stock[985] = 2
    run_wait(bot.loop())
    expect(withdrawn.calls).to_equal([(987, 5, 987), (985, 2, 985), (987, 5, 987)])
    expect(bot.targets[2].name).to_be('Potion (3)')
    expect(bot.targets[3].id).to_be(None)


test('bank selects only stocked IDs and preserves literal names', bank_ids)

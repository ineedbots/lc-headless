"""P6 quote consistency and interrupted trade outcomes."""
from rs2004.catalogs import Record
from rs2004.market import make_book, make_row, trade_row, sale_quantity, sale_price, appraise, build_catalog, resolve_by_name
from rs2004.catalogs.shops import unit_price, shop_buy_price, buyout_plan
from bots.marketmaker.logic import resolve_quote
import bots.jive_market_dumper as dumper
from rs2004.trade import trade
from rs2004.items import inventory


def result(value):
    return value
    yield


class Desk:
    purse = 10000
    def available(self, id):
        return 5
    def held(self, id):
        return 5

def quotes():
    records = [Record({'id': id, 'name': name, 'equippable': True}) for id, name in
               [[1163, 'Rune full helm'], [1127, 'Rune platebody'], [1079, 'Rune platelegs'], [1093, 'Rune plateskirt']]]
    cat = build_catalog(records)
    book = make_book('sets', 0, 1100, [make_row(id, 100, 100, sell=price) for id, price in
                                    [[1163, 100], [1127, 100], [1079, 500], [1093, 200]]])
    input = Record({'cat': cat, 'book': book, 'query': 'rune sets', 'side': 'selling', 'qty_implied': False})
    expect(resolve_quote(input).set.item_ids).to_equal([1163, 1127, 1093])
    input.requested = 1
    expect(resolve_quote(input).set.item_ids).to_equal([1163, 1127, 1079])
    input.requested = 10
    input = Record({'cat': cat, 'book': book, 'query': 'rune sets', 'side': 'selling', 'qty_implied': False,
                    'requested': 10, 'held': lambda id: 0 if id == 1079 else 5})
    chosen = resolve_quote(input).set
    expect(chosen.item_ids).to_equal([1163, 1127, 1093])
    intent = Record({'set': chosen, 'max_qty': 10})
    valued = appraise(book, cat, Desk(), 995, [], intent)
    expect(valued.owe).to_equal({1163: 2, 1127: 2, 1093: 2})
    expect(valued.total).to_be(804)
    expect(sale_quantity(10, 5, sale_price(book, intent), 1100)).to_be(2)


def eligibility():
    for first in [make_row(440, 100, selling=False), make_row(440, 100, buy=12, sell=12)]:
        book = make_book('duplicate', rows=[first, make_row(440, 100)])
        expect(trade_row(book, 440, 'selling')).to_be(None)
        expect(trade_row(book, 441, 'selling')).to_be(None)
    book = make_book('valid', rows=[make_row(440, 100)])
    expect(trade_row(book, 440, 'selling').id).to_be(440)
    cat = build_catalog([Record({'id': 987, 'name': 'Half of a key'})])
    expect([r.id for r in resolve_by_name(cat, 'loop half of keys')]).to_equal([987])


def curve():
    item = Record({'cost': 137, 'baseline': 10, 'obj': 'ore', 'name': 'Ore'})
    shop = Record({'sell': 1000, 'delta': 37, 'items': [item]})
    for stock in [0, 9, 10, 11, 1000]:
        expect(unit_price(item, shop, stock)).to_be(shop_buy_price(137, 10 - stock, 1000, 37))
    plan = buyout_plan(shop, {'ore': 10}, 500, ['ore'])
    expect(sum([line.est_cost for line in plan]) <= 500).to_be(True)
    units = plan[0].units
    expect(sum([shop_buy_price(137, n, 1000, 37) for n in range(units)])).to_be(plan[0].est_cost)
    expect(plan[0].est_cost + shop_buy_price(137, units, 1000, 37) > 500).to_be(True)


class Seller:
    maker = 'maker'
    def __init__(self):
        self.sales = []
    def set_status(self, text):
        pass
    def log(self, text):
        pass
    def note_sale(self, pile, gp):
        self.sales.append(gp)


def payment_case(mode):
    def run():
        scenario = mode
        scene = Scene()
        bot = Seller()
        state = {'screen': 'offer', 'coins': 0, 'declined': False}
        goods = [Fake(id=441, name='Iron ore', count=3)]
        pile = [Record({'id': 440, 'noted_id': 441, 'name': 'Iron ore', 'display_name': 'Iron ore', 'count': 3})]
        spy_on(trade, 'active', impl=lambda: state['screen'] != 'closed')
        spy_on(trade, 'on_offer_screen', impl=lambda: state['screen'] == 'offer')
        spy_on(trade, 'on_confirm_screen', impl=lambda: state['screen'] == 'confirm')
        spy_on(trade, 'partner', returns='intruder' if scenario == 'partner' else 'maker')
        spy_on(trade, 'confirm_ready', returns=True)
        spy_on(inventory, 'items', returns=[])
        spy_on(trade, 'pack', returns=[])
        spy_on(inventory, 'count_by_id', impl=lambda id: state['coins'])
        def mine():
            return [Fake(id=440, name='Iron ore', count=3)] if scenario == 'swap' and state['screen'] == 'confirm' else goods
        spy_on(trade, 'my_offer', impl=mine)
        def theirs():
            amount = 9 if scenario == 'reprice' and state['screen'] == 'confirm' else 10
            return [Fake(id=995, name='Coins', count=amount)]
        spy_on(trade, 'their_offer', impl=theirs)
        def accept():
            if state['screen'] == 'offer':
                state['screen'] = 'closed' if scenario == 'cancel' else 'confirm'
            else:
                state['screen'] = 'closed'
                state['coins'] = 9 if scenario == 'short' else (11 if scenario == 'extra' else 10)
            return True
        spy_on(trade, 'accept', impl=accept)
        def decline():
            state['declined'] = True
            state['screen'] = 'closed'
            return True
            yield
        spy_on(trade, 'decline', impl=decline)
        run_wait(dumper.Sell(bot)._accept(pile, 0, 10))
        expect(bot.sales).to_equal([10] if scenario == 'ok' else [])
        if scenario in ['partner', 'swap', 'reprice']:
            expect(state['declined']).to_be(True)
    return run


def batches():
    scene = Scene()
    bot = Seller()
    state = {'pack': [Fake(id=id, name='Same name', count=2) for id in range(100, 107)], 'offer': []}
    pile = [Record({'id': id, 'noted_id': None, 'name': 'Same name', 'display_name': 'Same name', 'count': 2}) for id in range(100, 107)]
    spy_on(trade, 'on_offer_screen', returns=True)
    spy_on(trade, 'my_offer', impl=lambda: state['offer'])
    spy_on(inventory, 'items', impl=lambda: state['pack'])
    spy_on(trade, 'pack', impl=lambda: state['pack'])
    def put(name, pick):
        item = [item for item in state['pack'] if pick(item)][0]
        state['pack'].remove(item)
        state['offer'].append(item)
        return True
    calls = spy_on(trade, 'offer_all', impl=put)
    expect(run_wait(dumper.Sell(bot)._put_up(pile))).to_be(True)
    expect(len(calls.calls)).to_be(7)
    expect(len(state['offer'])).to_be(7)


test('quotes select the largest complete affordable set and appraisals agree', quotes)
test('eligibility keeps first duplicate authoritative and aliases share plural fallback', eligibility)
test('shelf and buyout prices preserve rounding and budget', curve)
test('dumper offers more than one batch with same-name exact IDs', batches)
for mode in ['ok', 'swap', 'reprice', 'partner', 'short', 'extra', 'cancel']:
    test('dumper confirms and verifies receipt: ' + mode, payment_case(mode))


def stalled_batch():
    scene = Scene()
    bot = Seller()
    pack = [Fake(id=440, name='Iron ore', count=3)]
    pile = [Record({'id': 440, 'noted_id': 441, 'name': 'Iron ore', 'display_name': 'Iron ore', 'count': 3})]
    spy_on(trade, 'on_offer_screen', returns=True)
    spy_on(trade, 'pack', returns=pack)
    spy_on(trade, 'my_offer', returns=[])
    calls = spy_on(trade, 'offer_all', returns=True)
    expect(run_wait(dumper.Sell(bot)._put_up(pile))).to_be(False)
    expect(len(calls.calls)).to_be(1)
    pack[0].count = 2
    expect(run_wait(dumper.Sell(bot)._put_up(pile))).to_be(False)
    expect(len(calls.calls)).to_be(1)


test('an unchanged or incomplete pile stops without repeating offer clicks', stalled_batch)


class EmptyDumper(Seller):
    trades = 0
    gp = 0
    refused = []
    def open_bank(self):
        return True
        yield
    def dumpable(self, items):
        return []
    def note_bank(self, items):
        pass
    def request_finish(self, reason):
        self.sales.append(reason)


def empty_bank_case(acknowledged):
    def run():
        from rs2004.bank import bank
        scene = Scene()
        bot = EmptyDumper()
        spy_on(inventory, 'used', returns=0)
        spy_on(bank, 'is_open', returns=True)
        spy_on(bank, 'ready', returns=acknowledged)
        spy_on(bank, 'set_note_mode', impl=lambda on: result(True))
        spy_on(bank, 'items', returns=[])
        spy_on(bank, 'close', impl=lambda: result(True))
        run_wait(dumper.Restock(bot).execute())
        expect(len(bot.sales)).to_be(1 if acknowledged else 0)
    return run


test('a confirmed empty dumper bank ends the run', empty_bank_case(True))
test('an unread empty dumper bank retries without finishing', empty_bank_case(False))


def unowned_confirm():
    scene = Scene()
    bot = Seller()
    spy_on(trade, 'on_confirm_screen', returns=True)
    declined = spy_on(trade, 'decline', impl=lambda: result(True))
    accepted = spy_on(trade, 'accept', returns=True)
    run_wait(dumper.Sell(bot).execute())
    expect(len(declined.calls)).to_be(1)
    expect(len(accepted.calls)).to_be(0)


test('a resumed confirmation without an agreed pile is declined', unowned_confirm)

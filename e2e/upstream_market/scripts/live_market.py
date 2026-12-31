"""Real P6 maker/dumper tasks, exact seven-line receipt and banked takings."""
import json
import _core
from rs2004.activity import ScriptActivity
from rs2004.bot import LoopingBot, define_bot
from rs2004.market import PriceBooks, make_book, make_row, normalise_offer, offers_match
from rs2004.settings import SettingDef
from rs2004.trade import trade
from rs2004.catalogs.partner import _open_trade
from bots import market_maker as maker
from bots import jive_market_dumper as dumper

IDS = [440, 436, 438, 453, 447, 449, 451]


class PairedMaker(maker.MarketMaker):
    """Keep independent acceptance pairs from serving one another's customers."""

    def __init__(self, customer):
        self.expected_customer = customer

    def blocked(self, name):
        return not maker.same_name(name, self.expected_customer) or super().blocked(name)


class Acceptance(LoopingBot):
    def on_start(self):
        self.case = self.settings.str('case', 'mk')
        self.started = _core.step_time()
        self.activity = ScriptActivity(self.log)
        self.done = False
        start = _core.step_time()
        yield from execution.delay_ticks(20)
        self.log('ACCEPTANCE clock 20 ticks: ' + str(_core.step_time() - start))
        if self.case in ['mk', 'sm']:
            ids = IDS if self.case == 'mk' else [1163, 1127, 1079, 1093]
            PriceBooks.save([make_book('P6', 0, 1000, [make_row(id, 10, 100, buy=10, sell=11) for id in ids])])
            customer = self.settings.str('customer', '')
            assert customer, 'generated maker customer'
            paired = define_bot(name='MarketMaker', create=lambda: PairedMaker(customer), settings_schema=maker.SETTINGS)
            yield from self.activity.start(paired, {'price_book': 'P6', 'coin_float': 1000 if self.case == 'mk' else 200, 'advertise_seconds': 0})
        elif self.case == 'dp':
            yield from execution.delay_ticks(30)
            yield from self.activity.start(dumper.BOT, {'maker': self.settings.str('maker', ''), 'bank': 'Seers'})
        self.child = self.activity.child
        if self.case == 'by':
            yield from execution.delay_ticks(40)
            opened = yield from bank.open_nearest()
            assert opened, 'buyer bank'
            ready = yield from bank.wait_ready()
            assert ready, 'buyer bank contents'
            yield from bank.set_note_mode(False)
            yield from bank.withdraw_x_by_id(995, 66)
            yield from bank.close()
            # The booth can leave us outside the partner helper's two-tile request range.
            arrived = yield from traversal.walk_resilient(maker.DEFAULT_SPOT, radius=1, attempts=3, timeout_ms=60000, log=self.log)
            assert arrived, 'buyer trade rendezvous'
            yield from execution.delay_ticks(3)
            chat.say('buying 5 rune sets')
            yield from execution.delay_ticks(12)
            opened = yield from _open_trade(self.settings.str('maker', ''), self.log)
            assert opened, 'buyer trade'
            ready = yield from execution.delay_until(lambda: offers_match(normalise_offer(maker.live_catalog(), trade.their_offer()), {1163: 2, 1127: 2, 1093: 2}), 30000)
            assert ready, 'two complete skirt sets'
            assert trade.partner().lower() == self.settings.str('maker', '').lower(), 'buyer partner'
            offered = yield from trade.offer('Coins', 66)
            assert offered, 'buyer payment'
            trade.accept()
            ready = yield from execution.delay_until(trade.confirm_ready, 10000)
            assert ready, 'buyer confirmation'
            assert offers_match(normalise_offer(maker.live_catalog(), trade.their_offer()), {1163: 2, 1127: 2, 1093: 2}), 'buyer confirm goods'
            assert sum([item.count for item in trade.my_offer() if item.id == 995]) == 66, 'buyer confirm coins'
            trade.accept()
            closed = yield from execution.delay_until(lambda: not trade.active(), 10000)
            assert closed, 'buyer closed'
            landed = yield from execution.delay_until(lambda: all([sum([item.count for item in inventory.items() if item.id in [id, id + 1]]) == 2 for id in [1163, 1127, 1093]]), 5000)
            assert landed, 'buyer receipt'
            opened = yield from bank.open_nearest()
            assert opened, 'buyer return'
            yield from bank.deposit_inventory()
            ready = yield from bank.wait_ready()
            assert ready, 'buyer returned bank'
            ready = yield from execution.delay_until(lambda: all([bank.count_by_id(id) == 2 for id in [1163, 1127, 1093]]) and bank.count_by_id(995) == 934, 5000)
            assert ready, 'buyer exact bank receipt'
            for id in [1163, 1127, 1093]:
                assert bank.count_by_id(id) == 2, 'buyer banked set'
            assert bank.count_by_id(995) == 934, 'buyer remaining coins'
            yield from bank.close()
            self.report({'sets': 2, 'paid': 66})

    def loop(self):
        if self.done:
            return 600
        if self.case == 'by':
            return 600
        child = self.child
        complete = child.sold == 1 if self.case == 'sm' else (child.bought == 1 if self.case == 'mk' else child.trades == 1)
        if complete and not trade.active():
            self.activity.interrupt('P6 trade complete')
            yield from self.activity.loop()
            if self.case in ['mk', 'sm']:
                yield from maker.Settle(child).execute()
            if bank.is_open():
                yield from bank.close()
            opened = yield from bank.open_nearest()
            assert opened, 'result bank'
            ready = yield from bank.wait_ready()
            assert ready, 'result bank contents'
            if self.case == 'mk':
                ready = yield from execution.delay_until(lambda: all([bank.count_by_id(id) == 3 for id in IDS]), 5000)
                assert ready, 'maker bank receipt did not settle'
                assert all([inventory.count_by_id(id) == 0 for id in IDS]), 'maker goods deposited by Settle'
                for id in IDS:
                    assert bank.count_by_id(id) == 3, 'maker exact receipt ' + str(id)
                assert inventory.count_by_id(995) == 790, 'maker float after purchase'
                evidence = {'items': 21, 'kinds': 7, 'paid': child.gp_out, 'float': 790}
                assert child.gp_out == 210, 'maker payment'
            elif self.case == 'sm':
                ready = yield from execution.delay_until(lambda: bank.count_by_id(995) == 866 and bank.count_by_id(1163) == 1 and bank.count_by_id(1127) == 0 and bank.count_by_id(1093) == 1, 5000)
                assert ready, 'set maker bank receipt did not settle'
                assert child.gp_in == 66, 'set maker received coins'
                assert inventory.count_by_id(995) == 200, 'set maker retained float'
                assert bank.count_by_id(995) == 866, 'set maker excess banked'
                assert bank.count_by_id(1163) == 1 and bank.count_by_id(1127) == 0 and bank.count_by_id(1093) == 1, 'set maker remaining stock'
                evidence = {'sold_sets': 2, 'received': 66, 'float': 200, 'banked_gp': 866}
            else:
                assert child.gp == 210, 'dumper exact payment'
                yield from bank.deposit_inventory()
                ready = yield from execution.delay_until(lambda: bank.count_by_id(995) == 210, 5000)
                assert ready, 'dumper bank receipt did not settle'
                assert bank.count_by_id(995) == 210, 'dumper banked payment'
                for id in IDS:
                    assert bank.count_by_id(id) == 0, 'dumper remaining goods'
                evidence = {'trades': child.trades, 'banked_gp': 210}
            yield from bank.close()
            self.report(evidence)
            return 600
        assert _core.step_time() - self.started < 300000, 'P6 trade timeout'
        yield from self.activity.loop()
        return 600

    def report(self, evidence):
        evidence.update({'case': self.case, 'name': game.my_name(), 'passed': True,
                         'elapsed_ms': _core.step_time() - self.started})
        self.log('E2E_RESULT ' + json.dumps(evidence))
        self.done = True
        stop_account()


BOT = define_bot(name='UpstreamMarket', create=Acceptance, settings_schema={
    'case': SettingDef('string', 'mk', 'Case'), 'maker': SettingDef('string', '', 'Maker'),
    'customer': SettingDef('string', '', 'Generated customer')})

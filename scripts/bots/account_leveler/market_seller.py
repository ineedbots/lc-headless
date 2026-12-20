"""Sell a selected banked surplus lot through the verified dumper workflow."""

import _core
from bots.jive_market_dumper import JiveMarketDumper, _with_count
from bots.account_leveler.economy import sale_quantity
from bots.account_leveler.market import MAKER, STAND

SOLD = 'Sold a Seers supply lot'


class MarketSeller(JiveMarketDumper):
    def on_start(self):
        self.lot = None
        self.item_id = int(self.settings.num('item_id', -1))
        self.quantity = int(self.settings.num('quantity', 1000))
        self.supplier_only = self.settings.bool('supplier_only', False)
        if game.world() != 1:
            self.request_finish('Seers Market sales require World 1')
            return
        self.settings = SettingsBag({'maker': MAKER, 'bank': 'Seers'})
        yield from super().on_start()

    def dumpable(self, items):
        rows = super().dumpable(items)
        if bank.is_open() and bank.ready() and not trade.active():
            for row in rows:
                if row.id != self.item_id:
                    continue
                count = min(self.quantity, sale_quantity(row.name, row.count, self.supplier_only))
                if count > 0 and (row.stackable or row.noted_id is not None):
                    self.lot = _with_count(row, count)
                    return [self.lot]
            return []
        return [row for row in rows if self.lot is not None and row.id == self.lot.id and row.count == self.lot.count]

    def maker_near(self):
        maker = super().maker_near()
        return maker if maker is not None and STAND.distance_to(maker.tile) <= 5 else None

    def note_sale(self, lines, gp):
        super().note_sale(lines, gp)
        self.request_finish(SOLD)

    def on_stop(self, reason=None):
        if trade.active():
            _core.close_interfaces()

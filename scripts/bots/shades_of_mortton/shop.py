"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/shop.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal
import _core

import math
from rs2004.catalogs.record import Record

__all__ = ['note_id', 'withdraw_noted', 'MorttonShop']

from rs2004.quests.defs.mortton.areas import SM_NPC, SM_TILE
from rs2004.quests.defs.mortton.town import drive_once
from rs2004.market.catalog import live_catalog, noted_id, tradeable
from bots.shades_of_mortton.supply import held
COIN_RESERVE = 500
NONBASELINE_SUPPLIES = set([1513, 3448, 379, 2434, 139, 141, 143])


def purchase_budget(id):
    cost = (live_catalog().by_id.get(id).cost if live_catalog().by_id.get(id) is not None else None)
    if cost is None or cost < 0:
        return 0
    price = max(1, math.ceil(cost * ((1.3 if (id in NONBASELINE_SUPPLIES) else 6.3))))
    return max(0, ((held(995) - COIN_RESERVE) // price))


def note_id(id):
    return (noted_id(live_catalog(), id) if tradeable(id) else None)


def withdraw_noted(id, count):
    note = note_id(id)
    if not note or not isinstance(count, int) or isinstance(count, bool) or count < 0 or bank.count_by_id(id) < count or event_signal.pending():
        return False
    if count == 0:
        return True
    before = held(note)
    try:
        yield from bank.set_note_mode(True)
        yield from bank.withdraw_x_by_id(id, count, note)
        yield from execution.delay_until(lambda: held(note) >= before + count or event_signal.pending(), 5000)
        result = held(note) == before + count
    except Exception as error:
        yield from bank.set_note_mode(False)
        raise error
    yield from bank.set_note_mode(False)
    return result


class MorttonShop:
    _transaction = None

    def __init__(self, supply, wake):
        self._supply = supply
        self._wake = wake

    def open(self):
        if event_signal.pending():
            return False
        if shop.is_open():
            return True
        arrived = yield from self._supply.walk(SM_TILE.RAZMIRE)
        if not arrived:
            return False
        # His appearance is shared, but cure access belongs to each player.
        for attempt in range(3):
            awake = yield from self._wake()
            if event_signal.pending():
                return False
            if not awake:
                self._supply.log('Razmire cure interaction did not settle; retrying shop access')
                yield from execution.delay_ticks(2)
                continue
            keeper = npcs.query().name(SM_NPC.RAZMIRE).action('Trade-General-Store').within(12).nearest()
            if not keeper or not keeper.interact('Trade-General-Store'):
                self._supply.log('Razmire trade target changed; retrying shop access')
                yield from execution.delay_ticks(2)
                continue
            yield from execution.delay_until(lambda: shop.is_open() or chat_dialog.is_open() or chat_dialog.can_continue() or event_signal.pending(), 5000)
            if event_signal.pending():
                return False
            if shop.is_open():
                return True
            if not chat_dialog.is_open() and not chat_dialog.can_continue():
                self._supply.log('Razmire trade opened no interface; retrying shop access')
                yield from execution.delay_ticks(2)
                continue
            self._supply.log('Razmire answered with dialogue instead of a shop; rechecking cure access')
            dismissed = yield from drive_once(['Ok'], self._supply.log)
            if not dismissed:
                return False
        return False

    def budget(self, id):
        return purchase_budget(id)

    def pending(self):
        return self._transaction is not None

    def refill(self, id, target):
        _c4 = self.pending()
        if _c4:
            _w5 = yield from self.resume()
            _c4 = not (_w5)
        if _c4:
            return False
        if not isinstance(target, int) or isinstance(target, bool) or target < 0:
            return False
        for attempt in range(28):
            if held(id) >= target:
                return True
            note = note_id(id)
            if not note or event_signal.pending():
                return False
            budget = purchase_budget(id)
            available = min(5, target - held(id), held(note), inventory.free() - 2, budget)
            _c6 = available < 1
            if not _c6:
                _w7 = yield from self.open()
                _c6 = not (_w7)
            if _c6:
                return False
            stock = shop.stock()
            if not any([item.id == id for item in stock]) and len(stock) >= 40:
                return False
            row = ([item for item in reader.inventory(shop.side_com()) if item.id == note] or [None])[0]
            count = (5 if available >= 5 else 1)
            _v8 = ([_i for _i, action in enumerate(row._ops if row is not None else []) if (action.lower() if action is not None else None) == f'sell {count}'] or [-1])[0]
            op = (_v8 if _v8 is not None else -1)
            if not row or op < 0 or event_signal.pending():
                return False
            self._transaction = Record({
                'id': id,
                'note': note,
                'notes_before': held(note),
                'loose_before': held(id),
                'requested': count,
                'sold': 0,
                'purchased': 0,
                'buying': None,
            })
            loose_before = held(id)
            _core.inv_button(row, op + 1)
            _w9 = yield from self.resume()
            if not (_w9):
                # Shared stock can decay or be bought after our sale. A partial receipt
                # still advances the target; use remaining notes within the same bound.
                if event_signal.pending() or self.pending() or held(id) <= loose_before:
                    return False
        return held(id) >= target

    def resume(self):
        tx = self._transaction
        if not tx:
            return True
        if event_signal.pending():
            return False
        if not tx.sold:
            yield from execution.delay_until(lambda: held(tx.note) < tx.notes_before or event_signal.pending(), 5000)
            tx.sold = tx.notes_before - held(tx.note)
            if event_signal.pending():
                return False
            if tx.sold < 1 or tx.sold > tx.requested:
                return self._finish(False)
        if tx.buying is not None:
            yield from execution.delay_until(lambda: held(tx.id) > tx.buying or event_signal.pending(), 5000)
            tx.purchased = max(0, held(tx.id) - tx.loose_before)
            if event_signal.pending():
                return False
            if held(tx.id) <= tx.buying:
                return self._finish(False)
            tx.buying = None
        tx.purchased = max(0, held(tx.id) - tx.loose_before)
        if tx.purchased == tx.sold:
            return self._finish(True)
        _c10 = tx.purchased > tx.sold
        if not _c10:
            _w11 = yield from self.open()
            _c10 = not (_w11)
        if _c10:
            return (False if event_signal.pending() else self._finish(False))
        for attempt in range(5):
            if event_signal.pending():
                return False
            remaining = tx.sold - tx.purchased
            def stock_row():
                return ([item for item in shop.stock() if item.id == tx.id and item.count > 0] or [None])[0]
            # The backpack receipt can arrive before the updated shop inventory.
            if stock_row() is None:
                yield from execution.delay_until(lambda: stock_row() is not None or event_signal.pending(), 5000)
                if event_signal.pending():
                    return False
            row = stock_row()
            if not row or inventory.free() < 1 or held(995) <= COIN_RESERVE:
                return self._finish(False)
            budget = purchase_budget(tx.id)
            if budget < 1:
                return self._finish(False)
            count = (5 if remaining >= 5 and row.count >= 5 and budget >= 5 else 1)
            op = ([_i for _i, action in enumerate(row._ops) if (action.lower() if action is not None else None) == f'buy {count}'] or [-1])[0]
            if op < 0:
                return self._finish(False)
            tx.buying = held(tx.id)
            _core.inv_button(row, op + 1)
            yield from execution.delay_until(lambda: held(tx.id) > tx.buying or event_signal.pending(), 5000)
            tx.purchased = max(0, held(tx.id) - tx.loose_before)
            if event_signal.pending():
                return False
            if held(tx.id) <= tx.buying:
                return self._finish(False)
            tx.buying = None
            if tx.purchased == tx.sold:
                return self._finish(True)
            if tx.purchased > tx.sold:
                return self._finish(False)
        return self._finish(False)

    def _finish(self, success):
        tx = self._transaction
        self._transaction = None
        if not success:
            detail = ''
            if tx:
                detail = f': sold {tx.sold}/{tx.requested}, bought {tx.purchased}, notes {tx.notes_before}->{held(tx.note)}, loose {tx.loose_before}->{held(tx.id)}'
            self._supply.log('Razmire buyback failed; returning for supplies' + detail)
        return success

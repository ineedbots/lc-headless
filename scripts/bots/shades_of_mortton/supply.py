"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/supply.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.item_name import item_name

from rs2004.execution import event_signal

import math
from rs2004.catalogs import AXES
from rs2004.catalogs.record import Record

__all__ = ['held', 'counts', 'Supplies']

from rs2004.quests.defs.mortton.areas import SM_NPC, SM_TILE
from rs2004.quests.defs.mortton.town import drive_once
from bots.shades_of_mortton.policy import combine_pair, FOOD, FOOD_LOAD, OIL
from bots.shades_of_mortton.loot_policy import CHEST_LOOT, loot_baseline


def held(id):
    return inventory.count_by_id(id)


def counts():
    return {_k: _v for _k, _v in [[item.id, held(item.id)] for item in inventory.items()]}


MAGIC_LOGS = 1513
RAW_LOBSTER = 377
CAGE = 301
ARHEIN = Tile(2804, 3429, 0)


class Supplies:
    def __init__(self, log):
        self.log = log
        self.stock = {}

    def walk(self, tile, radius=2):
        if event_signal.pending():
            return False
        yield from modals.close_if_open()
        _result1 = yield from traversal.walk_resilient(tile, radius=radius, attempts=3, timeout_ms=240000, log=self.log)
        return _result1

    def bank(self):
        _w3 = yield from banking.open(log=self.log)
        _c2 = not (_w3)
        if not _c2:
            _w4 = yield from bank.wait_ready()
            _c2 = not (_w4)
        if _c2:
            return False
        yield from bank.deposit_inventory()
        _w5 = yield from execution.delay_until(lambda: inventory.used() == 0, 5000)
        if not (_w5):
            return False
        yield from bank.set_note_mode(False)
        self.stock = {_k: _v for _k, _v in [[item.id, item.count] for item in bank.items()]}
        return True

    def take(self, id, count, optional=False):
        qty = min(count, bank.count_by_id(id))
        if not qty:
            return optional
        if qty < count and not optional:
            return False
        before = held(id)
        _w7 = yield from bank.withdraw_x_by_id(id, qty)
        _c6 = _w7
        if _c6:
            _w8 = yield from execution.delay_until(lambda: held(id) >= before + qty, 5000)
            _c6 = _w8
        return _c6

    def pack(self, order):
        for id, qty in order:
            _c9 = qty > 0
            if _c9:
                _w10 = yield from self.take(id, qty)
                _c9 = not (_w10)
            if _c9:
                self.log(f'Could not withdraw {qty} of {item_name(id)}')
                return False
        _result11 = yield from bank.close()
        return _result11

    def heal(self):
        missing = skills.level('hitpoints') - skills.effective('hitpoints')
        if missing < 12 or held(FOOD) == 0:
            return True
        item = ([item for item in inventory.items() if item.id == FOOD] or [None])[0]
        if not item:
            return False
        before = held(FOOD)
        if not (item.interact('Eat')):
            return False
        _result12 = yield from execution.delay_until(lambda: held(FOOD) < before, 3000)
        return _result12

    def combat_ready(self):
        if event_signal.pending():
            return False
        yield from self.heal()
        return skills.effective('hitpoints') > 33 and held(FOOD) >= ((1 if game.in_combat() else 2))

    def food(self):
        _w13 = yield from self.bank()
        if not (_w13):
            return False
        raw = min(24, bank.count_by_id(RAW_LOBSTER))
        if raw > 0:
            _w14 = yield from self.pack([[RAW_LOBSTER, raw]])
            if not (_w14):
                return False
        else:
            if not bank.count_by_id(CAGE):
                raise RuntimeError('Bank a lobster pot before running ShadesOfMortton')
            _w15 = yield from self.pack([[CAGE, 1]])
            if not (_w15):
                return False
            shore = Tile(2845, 3431, 0)
            _w16 = yield from self.walk(shore)
            if not (_w16):
                return False
            idle = 0
            for ticks in range(3000):
                if not (held(RAW_LOBSTER) < 24):
                    break
                if event_signal.pending():
                    return False
                if chat_dialog.can_continue():
                    yield from chat_dialog.continue_()
                if not game.animating():
                    idle += 1
                if not game.animating() and idle >= 5:
                    spot = npcs.query().action('Cage').within(35).nearest()
                    if spot:
                        spot.interact('Cage')
                    else:
                        _w18 = yield from self.walk(shore)
                        if not (_w18):
                            return False
                    idle = 0
                yield from execution.delay_ticks(1)
        _c19 = not held(RAW_LOBSTER)
        if not _c19:
            _w20 = yield from self.walk(Tile(2817, 3443, 0), 0)
            _c19 = not (_w20)
        if _c19:
            return False
        before = held(FOOD)
        for attempt in range(70):
            if not (held(RAW_LOBSTER) > 0):
                break
            if event_signal.pending():
                return False
            if chat_dialog.can_continue():
                yield from chat_dialog.continue_()
            raw_count = held(RAW_LOBSTER)
            fish = ([item for item in inventory.items() if item.id == RAW_LOBSTER] or [None])[0]
            range_ = locs.query().name('Range').within(4).nearest()
            if not fish or not range_ or not (fish.use_on(range_)):
                return False
            yield from execution.delay_until(lambda: held(RAW_LOBSTER) < raw_count or chat_dialog.is_make_menu(), 6000)
            if chat_dialog.is_make_menu():
                yield from chat_dialog.make()
            yield from execution.delay_until(lambda: held(RAW_LOBSTER) < raw_count or event_signal.pending(), 6000)
        gained = held(FOOD) - before
        self.log(f'Cooked {gained} lobsters')
        return gained > 0

    def logs(self, sell=False):
        _w21 = yield from self.bank()
        if not (_w21):
            return False
        if sell and bank.count_by_id(MAGIC_LOGS) > 0:
            _w22 = yield from self.take(MAGIC_LOGS, min(24, bank.count_by_id(MAGIC_LOGS)))
            if not (_w22):
                return False
            yield from bank.close()
        else:
            axe = ([axe for axe in AXES if equipment.contains(axe.name) or bank.count(axe.name) > 0] or [None])[0]
            if not axe:
                raise RuntimeError('Bank a working axe before running ShadesOfMortton')
            _c23 = not equipment.contains(axe.name)
            if _c23:
                _w24 = yield from bank.withdraw_x(axe.name, 1)
                _c23 = not (_w24)
            if _c23:
                return False
            yield from bank.close()
            trees = Tile(2702, 3398, 0)
            _w25 = yield from self.walk(trees, 4)
            if not (_w25):
                return False
            idle = 0
            for ticks in range(5000):
                if not (held(MAGIC_LOGS) < 24):
                    break
                if event_signal.pending():
                    return False
                if chat_dialog.can_continue():
                    yield from chat_dialog.continue_()
                if not game.animating():
                    idle += 1
                if not game.animating() and idle >= 5:
                    tree = locs.query().name('Magic tree', 'Magic trees').action('Chop down').within(20).nearest()
                    if tree:
                        tree.interact('Chop down')
                    idle = 0
                yield from execution.delay_ticks(1)
        gathered = held(MAGIC_LOGS)
        self.log(f"Gathered {gathered} magic logs{(' for supplies' if sell else '')}")
        if not sell:
            return gathered > 0
        _c27 = not gathered
        if not _c27:
            _w28 = yield from self.walk(ARHEIN)
            _c27 = not (_w28)
        _c26 = _c27
        if not _c26:
            _w29 = yield from shop.open('Arhein')
            _c26 = not (_w29)
        if _c26:
            return False
        before = held(995)
        sold = yield from shop.sell('Magic logs', gathered)
        yield from shop.close()
        self.log(f'Sold {sold} gathered logs for {held(995) - before} coins')
        return sold > 0 and held(995) > before

    def combine(self, ids=None):
        if ids is None:
            ids = OIL
        for tries in range(40):
            if event_signal.pending():
                return False
            pair = combine_pair(inventory.items(), ids)
            if not pair:
                return True
            first = ([item for item in inventory.items() if item.slot == pair[0]] or [None])[0]
            second = ([item for item in inventory.items() if item.slot == pair[1]] or [None])[0]
            if not first or not second:
                return False
            before = ','.join([f'{item.slot}:{item.id}' for item in inventory.items()])
            if not (first.use_on(second)):
                return False
            _w30 = yield from execution.delay_until(lambda: ','.join([f'{item.slot}:{item.id}' for item in inventory.items()]) != before, 5000)
            if not (_w30):
                return False
        return False

    def make(self, count):
        _w31 = yield from self.bank()
        if not (_w31):
            return False
        _w32 = yield from self.take(MAGIC_LOGS, count)
        if not (_w32):
            return False
        need = count * 4
        for i in range(len(OIL)):
            if not (need > 0):
                break
            qty = min(bank.count_by_id(OIL[i]), math.ceil(need / (4 - i)), inventory.free())
            _c33 = qty > 0
            if _c33:
                _w34 = yield from self.take(OIL[i], qty)
                _c33 = not (_w34)
            if _c33:
                return False
            need -= qty * (4 - i)
        yield from bank.close()
        _result35 = yield from self.douse(count)
        return _result35

    def clear_vials(self):
        return self._discard([229])

    def clear_waste(self):
        return self._discard([229, 2959])

    def _discard(self, ids):
        for i in range(28):
            if event_signal.pending():
                return False
            vial = ([item for item in inventory.items() if (item.id in ids)] or [None])[0]
            if not vial:
                return True
            before = held(vial.id)
            if not (vial.interact('Drop')):
                return False
            _w36 = yield from execution.delay_until(lambda: held(vial.id) < before, 3000)
            if not (_w36):
                return False
        return all([held(id) == 0 for id in ids])

    def douse(self, count):
        _w37 = yield from self.combine()
        if not (_w37):
            return False
        before = held(3448)
        i = 0
        while i < count and held(OIL[0]) > 0 and held(MAGIC_LOGS) > 0:
            if event_signal.pending():
                return False
            oil = ([item for item in inventory.items() if item.id == OIL[0]] or [None])[0]
            logs = ([item for item in inventory.items() if item.id == MAGIC_LOGS] or [None])[0]
            previous = held(3448)
            if not oil or not logs or not (oil.use_on(logs)):
                return False
            _w38 = yield from execution.delay_until(lambda: held(3448) > previous, 5000)
            if not (_w38):
                return False
            i += 1
        _c39 = held(3448) > before
        if _c39:
            _w40 = yield from self.clear_vials()
            _c39 = _w40
        return _c39

    def sell_loot(self, before):
        if event_signal.pending():
            return False
        baseline = loot_baseline(before, counts(), set([item.id for item in equipment.items()]))
        loot = [item for item in inventory.items() if not item.noted and (item.id in CHEST_LOOT) and held(item.id) > ((baseline.get(item.id) if baseline.get(item.id) is not None else 0))]
        if not len(loot):
            return True
        _w41 = yield from self.walk(SM_TILE.RAZMIRE)
        if not (_w41):
            return False
        afflicted = npcs.query().name(SM_NPC.RAZMIRE_AFFLICTED).within(12).nearest()
        if afflicted:
            op = ([op for op in afflicted.actions() if ('talk' in op.lower())] or [None])[0]
            if op and afflicted.interact(op):
                yield from execution.delay_until(lambda: chat_dialog.can_continue() or chat_dialog.is_open(), 5000)
                yield from drive_once(['Ok'], self.log)
        shopkeeper = npcs.query().name(SM_NPC.RAZMIRE).action('Trade-General-Store').within(12).nearest()
        _c42 = not shopkeeper or not (shopkeeper.interact('Trade-General-Store'))
        if not _c42:
            _w43 = yield from execution.delay_until(lambda: shop.is_open(), 5000)
            _c42 = not (_w43)
        if _c42:
            return False
        try:
            result = yield from self._sell_loot(loot, baseline)
        except Exception as error:
            yield from shop.close()
            raise error
        yield from shop.close()
        return result

    def _sell_loot(self, loot, baseline):
        for item in loot:
            if event_signal.pending():
                return False
            _v44 = baseline.get(item.id)
            qty = held(item.id) - ((_v44 if _v44 is not None else 0))
            _c45 = qty > 0
            if _c45:
                _w46 = yield from shop.sell(item.name, qty, lambda entry: entry.id == item.id)
                _c45 = _w46 < qty
            if _c45:
                return False
        return True

    def load_food(self, qty=None):
        if qty is None:
            qty = FOOD_LOAD
        _result47 = yield from self.take(FOOD, qty)
        return _result47

    def load_tools(self):
        for id in [590, (3678 if bank.count_by_id(3678) else 2347)]:
            _w48 = yield from self.take(id, 1)
            if not (_w48):
                raise RuntimeError(f"Bank a {('tinderbox' if id == 590 else 'hammer')} before running ShadesOfMortton")
        return True

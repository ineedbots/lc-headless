"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/expedition.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal


__all__ = ['Expedition']

from bots.shades_of_mortton.advanced_policy import burn_batch, expedition_tier, hunt_batch
from bots.shades_of_mortton.combat import PRAYER_POTIONS
from rs2004.mortton.data import ID, reserve_key, SHADE_TIERS, spendable_silver_keys
from bots.shades_of_mortton.policy import FOOD, TRAVEL_FOOD_LOAD, oil_doses
from bots.shades_of_mortton.shop import MorttonShop, note_id, withdraw_noted
from bots.shades_of_mortton.supply import counts, held


class Expedition:
    phase = 'prepare'
    cycles = 0
    reason = ''
    _failures = 0
    _baseline = None
    _tier = 0
    _buyback_failed = False

    def __init__(self, supply, game, shop, combat, loot, options, temple):
        self._supply = supply
        self._game = game
        self._shop = shop
        self._combat = combat
        self._loot = loot
        self._options = options
        self._temple = temple

    @property
    def description(self):
        if self.phase == 'prepare':
            return 'Preparing supplies in Mortton'
        elif self.phase == 'oil':
            return 'Making sacred oil'
        elif self.phase == 'hunt':
            return f'Hunting {SHADE_TIERS[self._tier].name} shades'
        elif self.phase == 'burn':
            return 'Dousing logs and cremating remains'
        elif self.phase == 'chests':
            return 'Opening reward chests'
        elif self.phase == 'dispose':
            return 'Selling chest loot'

    def load(self):
        try:
            result = yield from self._load()
        except Exception as error:
            yield from bank.set_note_mode(False)
            raise error
        yield from bank.set_note_mode(False)
        return result

    def _load(self):
        yield from bank.set_note_mode(False)
        _w3 = yield from self._supply.take(FOOD, TRAVEL_FOOD_LOAD)
        _c2 = not (_w3)
        if not _c2:
            _w4 = yield from self._supply.take(ID.TINDERBOX, 1)
            _c2 = not (_w4)
        _c1 = _c2
        if not _c1:
            _w5 = yield from self._supply.take((3678 if bank.count_by_id(3678) else 2347), 1)
            _c1 = not (_w5)
        if _c1:
            return False
        key = reserve_key(self._supply.stock)
        _c6 = key is not None
        if _c6:
            _w7 = yield from self._supply.take(key, 1)
            _c6 = not (_w7)
        if _c6:
            return False
        spare_keys = spendable_silver_keys(self._supply.stock)
        keys = 6
        for spare in spare_keys:
            qty = min(keys, spare.count)
            _c8 = qty
            if _c8:
                _w9 = yield from self._supply.take(spare.id, qty)
                _c8 = not (_w9)
            if _c8:
                return False
            keys -= qty
        coins = min(50000, bank.count_by_id(ID.COINS))
        _c10 = (not len(spare_keys) and coins < 3000)
        if not _c10:
            _c11 = coins > 0
            if _c11:
                _w12 = yield from self._supply.take(ID.COINS, coins)
                _c11 = not (_w12)
            _c10 = (_c11)
        if _c10:
            return False
        serum = ([id for id in [3416, 3417, 3418, 3419, 3408, 3410, 3412, 3414] if bank.count_by_id(id) > 0] or [None])[0]
        if serum is not None:
            _w13 = yield from self._supply.take(serum, 1)
            if not (_w13):
                return False
        elif bank.count_by_id(592) > 0:
            _w14 = yield from self._supply.take(592, 1)
            if not (_w14):
                return False
        else:
            log = ([id for id in [1511, 1521, 1519, 1517, 1515, 1513] if bank.count_by_id(id) > 0] or [None])[0]
            _c15 = log is not None
            if _c15:
                _w16 = yield from self._supply.take(log, 1)
                _c15 = not (_w16)
            if _c15:
                return False
        paste = min(100, bank.count_by_id(ID.SWAMP_PASTE))
        _c17 = paste
        if _c17:
            _w18 = yield from self._supply.take(ID.SWAMP_PASTE, paste)
            _c17 = not (_w18)
        if _c17:
            return False
        source = (ID.MAGIC_LOGS if bank.count_by_id(ID.MAGIC_LOGS) else ID.MAGIC_PYRE_LOGS)
        logs = min(100, bank.count_by_id(source))
        _c19 = (not logs and not held(ID.MAGIC_LOGS) and not len(spare_keys))
        if not _c19:
            _c20 = logs > 0
            if _c20:
                _w21 = yield from withdraw_noted(source, logs)
                _c20 = not (_w21)
            _c19 = (_c20)
        if _c19:
            return False
        food = min(300, bank.count_by_id(FOOD))
        _c22 = food > 0
        if _c22:
            _w23 = yield from withdraw_noted(FOOD, food)
            _c22 = not (_w23)
        if _c22:
            return False
        if self._options.prayer and skills.level('prayer') >= 43:
            potion = ([potion for potion in PRAYER_POTIONS if bank.count_by_id(potion.id) > 0] or [None])[0]
            if potion:
                _w24 = yield from self._supply.take(potion.id, 1)
                if not (_w24):
                    return False
                notes = min(8, bank.count_by_id(potion.id))
                _c25 = notes
                if _c25:
                    _w26 = yield from withdraw_noted(potion.id, notes)
                    _c25 = not (_w26)
                if _c25:
                    return False
        if self._options.alch and skills.level('magic') >= 55:
            for id, cap in [[561, 100], [554, 500]]:
                qty = min(cap, bank.count_by_id(id))
                _c27 = qty
                if _c27:
                    _w28 = yield from self._supply.take(id, qty)
                    _c27 = not (_w28)
                if _c27:
                    return False
        banked_tier = max([-1] + [i for i, tier in enumerate(SHADE_TIERS) if bank.count_by_id(tier.remains) > 0])
        self._tier = (banked_tier if banked_tier >= 0 else expedition_tier(counts()))
        remains = SHADE_TIERS[self._tier].remains
        qty = min(28, logs, bank.count_by_id(remains), max(0, inventory.free() - ((10 if source == ID.MAGIC_LOGS else 5))))
        _c29 = qty
        if _c29:
            _w30 = yield from self._supply.take(remains, qty)
            _c29 = not (_w30)
        if _c29:
            return False
        _result31 = yield from bank.close()
        return _result31

    def _notes(self, id):
        note = note_id(id)
        return (0 if note is None else held(note))

    def _bank(self, reason):
        self.reason = reason
        if self._game.pending() or self._shop.pending():
            self._failures += 1
            return ('failure' if self._failures >= 8 else 'continue')
        return 'bank'

    def _failed(self):
        if event_signal.pending():
            return 'continue'
        self._failures += 1
        if self._failures < 3:
            return 'continue'
        self.reason = f'Could not complete: {self.description}'
        return 'failure'

    def _food(self):
        if held(FOOD) >= 4 or not self._notes(FOOD):
            return held(FOOD) >= 2 or self._combat.protected()
        target = min(4, held(FOOD) + max(0, inventory.free() - 2), held(FOOD) + self._notes(FOOD))
        if target < 2:
            return False
        _result32 = yield from self._shop.refill(FOOD, target)
        return _result32

    def step(self):
        if event_signal.pending():
            return 'continue'
        if self._game.pending() or self._shop.pending():
            if self._game.pending():
                _w34 = yield from self._game.resume()
                _c33 = _w34
            else:
                _w35 = yield from self._shop.resume()
                _c33 = _w35
            ok = _c33
            if event_signal.pending():
                return 'continue'
            if not ok:
                if self._game.pending() or self._shop.pending():
                    self._failures += 1
                    return ('failure' if self._failures >= 8 else 'continue')
                return self._bank('unfinished transaction')
            self._failures = 0
            return 'continue'
        _w36 = yield from self._supply.clear_waste()
        if not (_w36):
            return self._failed()
        _w37 = yield from self._combat.maintain()
        if not (_w37):
            if event_signal.pending():
                return 'continue'
            _c39 = not self._notes(FOOD)
            if not _c39:
                _w40 = yield from self._game.exit()
                _c39 = not (_w40)
            _c38 = _c39
            if not _c38:
                _w41 = yield from self._food()
                _c38 = not (_w41)
            if _c38:
                return ('continue' if event_signal.pending() else self._bank('food exhausted'))
            yield from shop.close()
            _w42 = yield from self._combat.maintain()
            if not (_w42):
                return self._bank('food exhausted')
            self._failures = 0
        stock = counts()
        if self.phase == 'prepare':
            carried = max([-1] + [i for i, tier in enumerate(SHADE_TIERS) if held(tier.remains) > 0])
            self._tier = (carried if carried >= 0 else expedition_tier(stock))
        remains = SHADE_TIERS[self._tier].remains
        if self.phase == 'prepare':
            if inventory.free() < 2:
                return self._bank('protected loot capacity')
            exited = yield from self._game.exit()
            if not exited:
                return self._failed()
            _w43 = yield from self._shop.open()
            if not (_w43):
                return (self._bank(self._temple.resupply_reason) if self._temple.resupply_reason else self._failed())
            _w44 = yield from self._food()
            if not (_w44):
                return ('continue' if event_signal.pending() else self._bank('food exhausted'))
            if self._options.prayer and not any([held(potion.id) > 0 for potion in PRAYER_POTIONS]):
                potion = ([potion for potion in PRAYER_POTIONS if self._notes(potion.id) > 0] or [None])[0]
                _c45 = potion and inventory.free() > 2 and self._shop.budget(potion.id) > 0
                if _c45:
                    _w46 = yield from self._shop.refill(potion.id, 1)
                    _c45 = not (_w46)
                if _c45:
                    return self._failed()
            yield from shop.close()
            if not held(remains) and len(spendable_silver_keys(counts())):
                self.phase = 'chests'
                self._failures = 0
                return 'continue'
            self.phase = (('burn' if held(remains) else 'hunt') if held(ID.MAGIC_PYRE_LOGS) or self._notes(ID.MAGIC_PYRE_LOGS) else 'oil')
        elif self.phase == 'oil':
            logs = held(ID.MAGIC_LOGS) + self._notes(ID.MAGIC_LOGS)
            if not logs:
                return self._bank('logs exhausted')
            _w47 = yield from self._game.exit()
            if not (_w47):
                return self._failed()
            yield from self._combat.stand_down()
            qty = min((1 if self._tier < 4 else 28), logs, held(remains) or float('inf'), max(1, ((inventory.free() - 5) // 2)))
            _w48 = yield from self._temple.local_oil(qty * 4)
            if not (_w48):
                return (self._bank(self._temple.resupply_reason) if self._temple.resupply_reason else self._failed())
            if oil_doses(counts()) < 4:
                return self._failed()
            self.phase = ('burn' if held(remains) else 'hunt')
        elif self.phase == 'hunt':
            total = held(ID.MAGIC_PYRE_LOGS) + self._notes(ID.MAGIC_PYRE_LOGS) + min(held(ID.MAGIC_LOGS) + self._notes(ID.MAGIC_LOGS), (oil_doses(stock) // 4))
            qty = hunt_batch(28, held(remains), total, inventory.free(), held(FOOD), self._combat.protected(), (3 if oil_doses(stock) >= 4 else 5))
            if qty <= 0:
                if held(remains):
                    self.phase = 'burn'
                elif len(spendable_silver_keys(stock)):
                    self.phase = 'chests'
                else:
                    return self._bank(('protected loot capacity' if total else 'logs or oil exhausted'))
                self._failures = 0
                return 'continue'
            before = held(remains)
            ok = yield from self._game.hunt(self._tier, qty)
            if event_signal.pending():
                return 'continue'
            if held(remains) <= before and not ok:
                return self._failed()
            self.phase = ('burn' if held(remains) >= before + qty else 'hunt')
        elif self.phase == 'burn':
            _w49 = yield from self._game.exit()
            if not (_w49):
                return self._failed()
            yield from self._combat.stand_down()
            if self._buyback_failed and not held(ID.MAGIC_PYRE_LOGS) and not held(ID.MAGIC_LOGS):
                return self._bank('log buyback unavailable')
            if not held(remains):
                self.phase = 'chests'
                self._failures = 0
                return 'continue'
            if not held(ID.MAGIC_PYRE_LOGS):
                source = (ID.MAGIC_PYRE_LOGS if self._notes(ID.MAGIC_PYRE_LOGS) else ID.MAGIC_LOGS)
                oils = (oil_doses(counts()) // 4)
                if source == ID.MAGIC_LOGS and not oils:
                    self.phase = 'oil'
                    self._failures = 0
                    return 'continue'
                qty = min(burn_batch(held(remains), held(source), self._notes(source), inventory.free()), (oils if source == ID.MAGIC_LOGS else held(remains)), held(source) + self._shop.budget(source))
                if not qty:
                    return self._bank(('coins exhausted' if self._shop.budget(source) <= 0 else 'logs or capacity exhausted'))
                if held(source) < qty:
                    restored = yield from self._shop.refill(source, qty)
                    if event_signal.pending() or self._shop.pending():
                        return 'continue'
                    if not restored:
                        self._buyback_failed = True
                        if not held(source):
                            return self._bank('log buyback unavailable')
                yield from shop.close()
                _c50 = source == ID.MAGIC_LOGS
                if _c50:
                    _w51 = yield from self._supply.douse(min(qty, held(source)))
                    _c50 = not (_w51)
                if _c50:
                    return self._failed()
            _w52 = yield from self._game.cremate(self._tier)
            if not (_w52):
                return self._failed()
        elif self.phase == 'chests':
            if not len(spendable_silver_keys(stock)):
                self.phase = 'dispose'
                self._failures = 0
                return 'continue'
            if inventory.free() < 5:
                return self._bank('chest loot capacity')
            if self._baseline is None:
                self._baseline = stock
            _w53 = yield from self._game.open_chests(3)
            if not (_w53):
                return self._failed()
            if event_signal.pending():
                return 'continue'
            self.phase = 'dispose'
        elif self.phase == 'dispose':
            _w54 = yield from self._game.exit()
            if not (_w54):
                return self._failed()
            yield from self._combat.stand_down()
            _c55 = self._baseline
            if _c55:
                _w56 = yield from self._loot.process(self._baseline, self._options.alch)
                _c55 = not (_w56)
            if _c55:
                return self._failed()
            if event_signal.pending():
                return 'continue'
            self._baseline = None
            self.cycles += 1
            self.phase = 'prepare'
        self._failures = 0
        return 'continue'

"""Bounded W1 clue supplies from rs2b0t 8210032 ClueMarket (MIT)."""

import json
import time

from bots.account_leveler.record import Record
from bots.account_leveler.market_supply import MarketBuyer
from rs2004.catalogs import food_forms
from rs2004.clues.data import CLUE_DB, CASKET_IDS
from rs2004.clues.plan import GUARDIAN_WEAPON_IDS, SUPERANTI, SHARK_ID, MIN_SHARKS, TRAIL_FOOD_CAP
from rs2004.clues.plan import hard_clue_kit
from rs2004.clues.guardian import hard_kit_snapshot
from rs2004.market import live_catalog, resolve_by_name

RETRY_MS = 5 * 60000


def requirements(clue_id, food, food_count):
    row = CLUE_DB.get(clue_id)
    if row is None:
        return []
    needs = []
    if '_hard_' in row['obj']:
        if hard_clue_kit(hard_kit_snapshot(True)) in ['attack', 'lost-city']:
            return []
        needs += [Record({'choices': GUARDIAN_WEAPON_IDS, 'target': 1}),
                  Record({'choices': [dose['id'] for dose in SUPERANTI], 'buy': [dose['id'] for dose in SUPERANTI if dose['doses'] >= 3], 'target': 1, 'batch': 50}),
                  Record({'choices': [SHARK_ID], 'target': MIN_SHARKS})]
    elif food:
        ids = []
        for name in food_forms(food):
            ids += [item.id for item in resolve_by_name(live_catalog(), name, exact_only=True)]
        if ids:
            needs.append(Record({'choices': ids, 'target': min(TRAIL_FOOD_CAP, food_count)}))
    # The solver acquires ordinary tools from their local shops and spawns.
    return needs


class ClueMarket(Task):
    def __init__(self, food, food_count, log):
        Task.__init__(self, label='wait for clue supplies')
        self.food = food
        self.food_count = food_count
        self.log = log
        self.retry_at = 0
        self.incident = None

    def validate(self):
        return time.time() * 1000 < self.retry_at

    def execute(self):
        yield from execution.delay_ticks(5)

    def owned(self, need):
        return sum([item.count for item in bank.items() + inventory.items() + equipment.items()
                    if item.id in need.choices and not item.noted])

    def wait(self, clue_id, reason):
        if self.incident is None or self.incident['clue_id'] != clue_id:
            self.incident = {'kind': 'clue', 'clue_id': clue_id, 'step': 'restock clue supplies',
                             'reason': reason, 'status': 'open', 'retry_ms': RETRY_MS}
            self.log('[clue-incident] ' + json.dumps(self.incident))
        self.log(reason + '. Retrying clue supplies in 5 minutes.')
        self.retry_at = time.time() * 1000 + RETRY_MS

    def room(self, clue_id):
        row = CLUE_DB.get(clue_id) or {}
        protected = set(CLUE_DB.keys()) | set(CASKET_IDS.keys())
        if row.get('puzzle'):
            protected.add(row['puzzle']['id'])
        if row.get('key_from'):
            protected.add(row['key_from']['key_id'])
        yield from bank.deposit_all_matching(lambda name, item_id: item_id not in protected)
        if inventory.free() < 2:
            raise RuntimeError('Insufficient backpack space for clue supplies')

    def shortage(self, clue_id, need):
        cat = live_catalog()
        for item_id in need.choices:
            if self.owned(need) >= need.target:
                break
            note_id = cat.noted_of.get(item_id)
            if note_id is None:
                continue
            if bank.count_by_id(note_id) > 0:
                yield from self.room(clue_id)
                drawn = yield from bank.withdraw_x_by_id(note_id, bank.count_by_id(note_id))
                if not drawn:
                    raise RuntimeError('Could not collect banked supply notes')
            held = inventory.count_by_id(note_id)
            if held > 0:
                before = bank.count_by_id(item_id)
                deposited = yield from bank.deposit_x_by_id(note_id, held)
                confirmed = yield from execution.delay_until(lambda: bank.count_by_id(item_id) >= before + held, 4000)
                if not deposited or not confirmed:
                    raise RuntimeError('Could not verify the unnoted clue supplies')
        return max(0, need.target - self.owned(need))

    def prepare(self, clue_id):
        if self.validate():
            return False
        # Accounts stay on their configured world. Local acquisition remains available everywhere.
        if game.world() != 1:
            return True
        try:
            ready = yield from bank.wait_ready()
            backpack = yield from bank.backpack_ready(log=self.log)
            if not ready or not backpack or inventory.count_by_id(clue_id) == 0:
                return False
            for need in requirements(clue_id, self.food, self.food_count):
                missing = yield from self.shortage(clue_id, need)
                if not missing:
                    continue
                quantity = need.batch or missing
                choices = need.buy or need.choices
                for item_id in choices:
                    if event_signal.pending():
                        return False
                    if item_id not in live_catalog().by_id:
                        continue
                    yield from self.room(clue_id)
                    coins = bank.count('Coins') + inventory.count('Coins')
                    reserve = max(200, coins // 10)
                    budget = min(50000, coins - reserve)
                    if budget < quantity:
                        raise RuntimeError('Insufficient GP for clue supplies after the reserve')
                    funding = max(0, budget + reserve - inventory.count('Coins'))
                    funded = True
                    if funding:
                        funded = yield from bank.withdraw_x('Coins', funding)
                    closed = yield from bank.close()
                    if not funded or not closed:
                        raise RuntimeError('Could not fund the clue supply order')
                    yield from MarketBuyer().buy(Record({'id': item_id, 'quantity': quantity, 'exact_quantity': True,
                                                        'world': 1, 'budget': budget, 'reserve': reserve,
                                                        'max_unit_price': budget // quantity, 'log': self.log}))
                    opened = yield from bank.open_nearest()
                    if not opened:
                        raise RuntimeError('Could not reopen the bank after clue shopping')
                    missing = yield from self.shortage(clue_id, need)
                    if not missing:
                        break
                if self.owned(need) < need.target:
                    raise RuntimeError('No affordable Seers stock for the clue kit')
            if self.incident and self.incident['clue_id'] == clue_id:
                self.incident['status'] = 'recovered'
                self.log('[clue-incident] ' + json.dumps(self.incident))
                self.incident = None
            return True
        except Exception as error:
            if event_signal.pending():
                raise
            self.wait(clue_id, str(error))
            return False

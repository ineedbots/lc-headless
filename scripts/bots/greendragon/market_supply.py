"""Verified W1 hunt supplies from rs2b0t 8210032 redArmourShop (MIT)."""

from bots.account_leveler.market_supply import MarketBuyer
from bots.account_leveler.record import Record
from rs2004.market import live_catalog


def owned(choices):
    ids = [piece.id for piece in choices]
    return any([item.id in ids and not item.noted and item.count > 0 for item in inventory.items() + bank.items() + equipment.items()])


def redeem_notes(choices):
    for piece in choices:
        if owned(choices):
            return True
        note_id = live_catalog().noted_of.get(piece.id)
        if note_id is None:
            continue
        if inventory.count_by_id(note_id) == 0 and bank.count_by_id(note_id) > 0:
            if inventory.free() < 1:
                raise RuntimeError('Make room for the hunt supply note.')
            withdrawn = yield from bank.withdraw_x_by_id(note_id, bank.count_by_id(note_id))
            if not withdrawn:
                raise RuntimeError('Could not collect the banked ' + piece.name + ' note.')
            if owned(choices):
                return True
        notes = inventory.count_by_id(note_id)
        if notes > 0:
            before = bank.count_by_id(piece.id)
            deposited = yield from bank.deposit_x_by_id(note_id, notes)
            confirmed = yield from execution.delay_until(lambda: bank.count_by_id(piece.id) >= before + notes, 4000)
            if not deposited or not confirmed:
                raise RuntimeError('Could not verify the unnoted ' + piece.name + ' in the bank.')
    return owned(choices)


def buy_missing(choices, quantity, log, buy_choices=None):
    have = yield from redeem_notes(choices)
    if have:
        return True
    if game.world() != 1:
        return False
    ready = yield from bank.wait_ready()
    backpack = yield from bank.backpack_ready(log=log)
    if not ready or not backpack:
        raise RuntimeError('Could not read the bank and backpack for hunt supplies.')
    for piece in buy_choices if buy_choices is not None else choices:
        if event_signal.pending():
            return False
        if piece.id not in live_catalog().by_id:
            continue
        if inventory.free() < 2:
            yield from bank.deposit_all_matching(lambda name, item_id: True)
        if inventory.free() < 2:
            raise RuntimeError('Could not make room for the hunt supply order.')
        coins = bank.count('Coins') + inventory.count('Coins')
        reserve = max(200, coins // 10)
        budget = coins - reserve
        if budget < quantity:
            raise RuntimeError('No coins available for ' + piece.name + ' after the shopping reserve.')
        funding = max(0, budget + reserve - inventory.count('Coins'))
        funded = True
        if funding:
            funded = yield from bank.withdraw_x('Coins', funding)
        closed = yield from bank.close()
        if not funded or not closed:
            raise RuntimeError('Could not fund the hunt supply order.')
        yield from MarketBuyer().buy(Record({'id': piece.id, 'quantity': quantity, 'exact_quantity': True,
                                            'world': 1, 'budget': budget, 'reserve': reserve,
                                            'max_unit_price': budget // quantity, 'log': log}))
        opened = yield from bank.open_nearest()
        if not opened:
            raise RuntimeError('Could not reopen the bank after hunt shopping.')
        have = yield from redeem_notes(choices)
        if have:
            return True
    return False


def stock_armour(groups, log):
    for group in groups:
        stocked = yield from buy_missing(group.candidates, 1, log, [piece for piece in group.candidates if piece.plain])
        if not stocked:
            return False
    return True

"""Optional W1 spear supply from rs2b0t 8210032 (MIT)."""

from bots.account_leveler.record import Record
from bots.account_leveler.market_supply import MarketBuyer
from rs2004.quests.defs.tbwt.areas import TB_SPEARS
from rs2004.quests.engine.quest_steps import custom_step


class TamayuSpearMarket:
    def __init__(self, log):
        self.log = log
        self.tried = False

    def offer(self):
        if self.tried or game.world() != 1:
            return None
        return custom_step('buy a spear for Tamayu at W1 Seers Market', self.buy)

    def buy(self, log=None):
        self.tried = True
        opened = yield from bank.open_nearest()
        if not opened:
            return False
        choices = []
        for spear in TB_SPEARS:
            choices += [Record({'id': spear.kp_id, 'name': spear.kp_name}), Record({'id': spear.id, 'name': spear.name})]
        for choice in choices:
            if inventory.count_by_id(choice.id) > 0 or equipment.contains(choice.name):
                yield from bank.close()
                return True
            if bank.count_by_id(choice.id) > 0:
                unnoted = yield from bank.set_note_mode(False)
                if not unnoted:
                    yield from bank.close()
                    return False
                drawn = yield from bank.withdraw_x_by_id(choice.id, 1)
                yield from bank.close()
                return drawn and inventory.count_by_id(choice.id) > 0
        coins = bank.count('Coins') + inventory.count('Coins')
        budget = max(0, min(50000, coins - 200))
        if budget < 1:
            yield from bank.close()
            return False
        missing = max(0, budget + 200 - inventory.count('Coins'))
        funded = True
        if missing:
            funded = yield from bank.withdraw_x('Coins', missing)
        closed = yield from bank.close()
        if not funded or not closed:
            return False
        for spear in TB_SPEARS:
            bought = yield from MarketBuyer().buy(Record({'id': spear.id, 'quantity': 1, 'exact_quantity': True, 'world': 1, 'budget': budget, 'reserve': 200, 'max_unit_price': budget, 'log': self.log}))
            if bought:
                if inventory.count_by_id(spear.id) > 0:
                    return True
                opened = yield from bank.open_nearest()
                if not opened:
                    return False
                yield from bank.deposit_all_matching(lambda name, item_id: True)
                unnoted = yield from bank.set_note_mode(False)
                if not unnoted:
                    yield from bank.close()
                    return False
                drawn = yield from bank.withdraw_x_by_id(spear.id, 1)
                yield from bank.close()
                return drawn and inventory.count_by_id(spear.id) > 0
        self.log('No spear collected at Seers Market; hunting Jogres for the spear.')
        return False

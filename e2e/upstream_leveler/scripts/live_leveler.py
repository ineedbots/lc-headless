"""Exercise actual selected children and market exchange, using prepared prerequisites."""
import json
import _core
from bots.account_leveler.record import Record
from bots.account_leveler.planner import enabled_skills, empty_memory
from bots.account_leveler.methods import method_for
from bots.account_leveler.manifests import manifest_for
from bots.account_leveler.hard_clues import hard_clue_plan
from bots.account_leveler.crowding import CrowdWatch, training_area, crowd_key, CROWD_COOLDOWN
from bots.account_leveler.supplies import game_supply_port, provision, stock_counts
from rs2004.activity import ScriptActivity
from rs2004.market import PriceBooks, make_book, make_row
from bots import market_maker as maker
import bots.account_leveler.market_supply as supply
from bots.account_leveler import market as market_base


class Acceptance(LoopingBot):
    def on_start(self):
        self.case = self.settings.str('case')
        self.started = _core.step_time()
        self.done = False
        self.activity = ScriptActivity(self.log)
        self.memory = empty_memory()
        self.watch = CrowdWatch()
        self.plan = None
        self.step = 0
        self.initial_xp = skills.xp('agility')
        start = _core.step_time()
        yield from execution.delay_ticks(20)
        self.log('ACCEPTANCE clock 20 ticks: ' + str(_core.step_time() - start))
        if self.case == 'mk':
            PriceBooks.save([make_book('P7', 0, 1000000, [make_row(440, 10, 1000, buy=10, sell=11)])])
            yield from self.activity.start(maker.BOT, {'price_book': 'P7', 'coin_float': 1000, 'advertise_seconds': 0})
        elif self.case == 'by':
            yield from execution.delay_ticks(60)
            opened = yield from bank.open_nearest()
            assert opened, 'buyer bank'
            ready = yield from bank.wait_ready()
            assert ready, 'buyer stock'
            took = yield from bank.withdraw_x_by_id(995, 20000)
            assert took and inventory.count_by_id(995) == 20000, 'buyer funding'
            self.log('Buyer funded: ' + str(inventory.count_by_id(995)))
            yield from bank.close()
            # Generated partner names are isolated to this acceptance wrapper.
            supply.MAKER = self.settings.str('maker')
            market_base.MAKER = supply.MAKER
            buyer = supply.MarketBuyer()
            ok = yield from buyer.buy(Record({'id': 440, 'quantity': 27, 'world': game.world(), 'reserve': 200, 'budget': 19800, 'log': self.log}))
            assert ok, 'P7 exact supply fill'
            opened = yield from bank.open_nearest()
            assert opened, 'receipt bank'
            yield from bank.deposit_inventory()
            settled = yield from execution.delay_until(lambda: bank.count_by_id(440) == 1000 and bank.count_by_id(995) == 9000 and inventory.used() == 0, 5000)
            assert settled, 'exact banked goods and payment'
            yield from bank.close()
            self.report({'received': 1000, 'paid': 11000, 'banked_gp': 9000})
        elif self.case in ['hi', 'cl']:
            opened = yield from bank.open_nearest()
            assert opened, 'planner bank'
            ready = yield from bank.wait_ready()
            assert ready, 'planner stock'
            s = self.snapshot()
            if self.case == 'cl':
                # Only completed prerequisite flags are prepared; the missing Agility level is earned.
                s.quests['Lost City'] = True
                s.quests['Dragon Slayer'] = True
                s.hard_clues = True
                self.plan = hard_clue_plan(s, self.memory, lambda: 0)
                assert self.plan.prerequisite_levels.get('agility') == 15, 'clue queues Agility 15'
                assert self.plan.objective == 'hard-clues', 'original clue objective'
            else:
                self.plan = method_for(s, 'fletching', self.memory, lambda: 0)
                assert self.plan.settings.get('material') == 'Yew logs' and self.plan.settings.get('product') == 'Short bow', '65 recipe'
            yield from provision(self.plan, game_supply_port(self.log))
            if self.plan.travel:
                arrived = yield from traversal.walk_resilient(self.plan.travel, radius=3, log=self.log)
                assert arrived, 'activity arrival'
            yield from self.activity.start(manifest_for(self.plan.script), {key: value for key, value in self.plan.settings.items()})
        elif self.case == 'cr':
            s = self.snapshot()
            self.plan = method_for(s, 'mining', self.memory, lambda: 0)
            self.area = training_area(self.plan)
            assert self.area is not None and self.area.spot.distance_to(game.tile()) <= self.area.radius, 'real mining site'

    def snapshot(self):
        return Record({'levels': {skill: skills.level(skill) for skill in enabled_skills}, 'stock': stock_counts(bank.items() + inventory.items() + equipment.items()),
                       'quests': {quest.name: quest.status == 'complete' for quest in quests.all()}, 'target': 70,
                       'bank_ready': bank.ready(), 'now': _core.step_time(), 'wilderness': False})

    def loop(self):
        if self.done:
            return 600
        assert _core.step_time() - self.started < 1100000, 'P7 scenario deadline'
        if self.case in ['ca', 'cb']:
            if _core.step_time() - self.started > 120000:
                self.report({'neighbor': True})
            return 600
        if self.case == 'cr':
            if self.watch.observe(_core.step_time(), self.area, game.tile(), game.my_name(), players.all()):
                self.memory.cooldowns[crowd_key(self.area.spot)] = _core.step_time() + CROWD_COOLDOWN
                s = self.snapshot()
                s.now = _core.step_time()
                alternative = method_for(s, 'mining', self.memory, lambda: 0)
                assert alternative and crowd_key(training_area(alternative).spot) != crowd_key(self.area.spot), 'different mining camp'
                arrived = yield from traversal.walk_resilient(training_area(alternative).spot, radius=3, timeout_ms=240000, log=self.log)
                assert arrived, 'relocated to alternate camp'
                self.report({'crowd_key': crowd_key(self.area.spot), 'relocated': crowd_key(training_area(alternative).spot)})
            return 600
        if self.case == 'mk' and self.activity.child.gp_in >= 11000:
            self.activity.stop()
            self.report({'received_gp': 11000})
            return 600
        if self.case == 'hi' and bank.count_by_id(68) >= 14:
            self.activity.stop()
            s = self.snapshot()
            s.levels['fletching'] = 70
            s.stock['yew logs'] = 28
            next_plan = method_for(s, 'fletching', self.memory, lambda: 0)
            assert next_plan.settings.get('product') == 'Long bow', '70 recipe transition'
            self.report({'level': 65, 'yew_shortbows_banked': bank.count_by_id(68), 'next_recipe_at_70': 'Long bow'})
            return 600
        if self.case == 'cl' and skills.level('agility') >= 15 and self.activity.child.can_leave():
            self.activity.stop()
            self.report({'prerequisite': 'agility', 'level': skills.level('agility'), 'xp_gained': skills.xp('agility') - self.initial_xp, 'objective': self.plan.objective})
            return 600
        yield from self.activity.loop()
        return 600

    def report(self, evidence):
        evidence.update({'case': self.case, 'name': game.my_name(), 'passed': True, 'elapsed_ms': _core.step_time() - self.started})
        self.log('E2E_RESULT ' + json.dumps(evidence))
        self.done = True
        stop_account()


BOT = define_bot(name='UpstreamLeveler', create=Acceptance, settings_schema={
    'case': SettingDef('string', 'hi'), 'maker': SettingDef('string', '')})

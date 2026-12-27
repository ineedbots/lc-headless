"""Normal-tick P5 outcomes using real bot tasks and untouched runtime world state."""
import json
import _core
from rs2004.activity import ScriptActivity
from rs2004.bot import LoopingBot, define_bot
from rs2004.settings import SettingDef
from bots import smithing_bot as smith
from bots import bank_fletcher as fletcher
from bots import gnome_magic_chopper as gnome
from bots import nature_crafter as rc
from bots import brimhaven_agility as arena


class PlankProbe:
    def log(self, message):
        log(message)

    def platform(self):
        here = game.tile()
        return arena.platform_at(here.x, here.z) if here is not None else -1

    def in_pit_now(self):
        return game.tile() is not None and game.tile().level == 0

    def note_fall(self):
        log('ACCEPTANCE plank changed during crossing; recovering through the real climbing rope')


class Acceptance(LoopingBot):
    def on_start(self):
        self.case = self.settings.str('case', 'sc')
        self.started = _core.step_time()
        start = self.started
        yield from execution.delay_ticks(20)
        self.log('ACCEPTANCE clock 20 ticks: ' + str(_core.step_time() - start))
        self.done = False
        self.activity = ScriptActivity(self.log)
        self.child = None
        if self.case in ['sc', 'sw']:
            yield from self.activity.start(smith.BOT, {'bar': 'Steel', 'product': 'Chainbody' if self.case == 'sc' else 'Warhammer'})
        elif self.case in ['fs', 'fc']:
            yield from self.activity.start(fletcher.BOT, {'mode': 'string' if self.case == 'fs' else 'cut+string', 'material': 'Logs', 'product': 'Short bow'})
        elif self.case == 'gf':
            assert inventory.used() == 28 and inventory.count('Strange fruit') == 1, 'fruit pack seed'
            yield from self.activity.start(gnome.BOT, {'fletch_logs': False})
            self.activity.child.gear_ready = True
        elif self.case == 'lw':
            yield from self.activity.start(rc.BOT, {'mode': 'Solo', 'rune': 'Law runes'})

    def finish(self, evidence):
        if self.activity.child is not None:
            self.activity.interrupt('acceptance complete')
            yield from self.activity.loop()
        if bank.is_open():
            yield from bank.close()
        evidence.update({'case': self.case, 'name': game.my_name(), 'passed': True,
                         'elapsed_ms': _core.step_time() - self.started, 'tile': str(game.tile())})
        self.log('E2E_RESULT ' + json.dumps(evidence))
        self.done = True
        stop_account()

    def loop(self):
        if self.done:
            return 600
        if self.case == 'pl':
            edge = arena.Edge(5, 6, 'plank', 1, 'interact', 'Plank', 'Walk-on')
            bot = PlankProbe()
            source = bot.platform()
            dest = 6 if source == 5 else 5
            assert source in [5, 6], 'plank start'
            selected = arena.find_edge_loc(edge, source, dest)
            if selected is None:
                yield from execution.delay_ticks(2)
                return 600
            self.step = getattr(self, 'step', 0) + 1
            assert self.step <= 5, 'plank crossing exhausted five attempts'
            self.log('ACCEPTANCE intact row ' + str(selected.tile()))
            yield from arena.cross_edge(bot, edge, source, dest)
            if bot.in_pit_now():
                # The production task retries on later loops if the fall still owns
                # movement or the rope approach outlasts its first bounded attempt.
                for recovery in range(3):
                    yield from execution.delay_ticks(2)
                    yield from arena.ClimbOutOfPit(bot).execute()
                    if not bot.in_pit_now():
                        break
                assert not bot.in_pit_now(), 'plank fall recovery exhausted three rope attempts'
                return 600
            x, z = arena.PILLARS[dest]
            landing = Tile(x, z, 3)
            landed = yield from execution.delay_until(lambda: game.tile() is not None and game.tile().level == 3
                                                       and landing.distance_to(game.tile()) <= 2 and not game.animating(), 10000)
            assert landed, 'plank did not reach the destination island'
            yield from self.finish({'source': source, 'dest': dest, 'row': selected.tile().z, 'attempts': self.step})
            return 600
        child = self.activity.child
        if child is not None:
            self.child = child
        if self.case in ['sc', 'sw'] and self.activity.outcome is not None:
            product_id = 1105 if self.case == 'sc' else 1339
            opened = yield from bank.open_nearest()
            assert opened, 'result bank'
            ready = yield from bank.wait_ready()
            assert ready, 'result contents'
            assert bank.count_by_id(product_id) >= 2, 'products not banked'
            assert inventory.count_by_id(1339) == 0, 'warhammer retained as tool'
            assert bank.count('Steel bar') == 2, 'last two bars not banked'
            yield from self.finish({'product_id': product_id, 'banked': bank.count_by_id(product_id), 'bars_left': 2})
        elif self.case in ['fs', 'fc'] and inventory.count_by_id(841) == 3 and inventory.count_by_id(1777) == 0:
            yield from self.finish({'bows': 3, 'strings': 0, 'trips': self.child.trips})
        elif self.case == 'gf' and self.child is not None and self.child.bank_trips > 0:
            assert inventory.count('Strange fruit') == 0 and inventory.used() < 28, 'fruit not banked'
            yield from self.finish({'trips': self.child.bank_trips, 'pack': inventory.used()})
        elif self.case == 'lw' and self.child is not None and self.child.crafted >= 27 and not rc.in_temple(self.child.conf):
            yield from self.child.walk_to(self.child.conf.runner_bank, 3)
            opened = yield from rc.open_route_bank(self.child.conf, self.child.conf.runner_bank)
            assert opened, 'law return bank'
            yield from bank.deposit_all_matching(lambda name, id: id != 1458)
            assert bank.count('Law rune') >= 27 and len(equipment.items()) == 0, 'law gear or deposit'
            yield from self.finish({'crafted': self.child.crafted, 'law_banked': bank.count('Law rune'), 'worn': len(equipment.items())})
        elif self.activity.outcome is not None:
            raise RuntimeError('activity ended before acceptance: ' + self.activity.outcome.reason)
        else:
            yield from self.activity.loop()
        return 600


BOT = define_bot(name='UpstreamProduction', create=Acceptance, settings_schema={'case': SettingDef('string', 'sc')})

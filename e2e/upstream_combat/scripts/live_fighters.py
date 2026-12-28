"""Observe real fights, last-food consumption and a restock return; never alters runtime game state."""
import json
import _core
from bots.auto_fighter import BOT as AUTO
from bots.fire_giant import BOT as FIRE
from bots.firegiant.logic import DEFAULT_MELEE_TILE
from rs2004 import execution
from rs2004.activity import ScriptActivity
from rs2004.bank import bank
from rs2004.bot import LoopingBot, define_bot
from rs2004.game import game, chat
from rs2004.geometry import Tile
from rs2004.settings import SettingDef
from rs2004.traversal import traversal
from rs2004.catalogs.tasks import sustain


class Acceptance(LoopingBot):
    def on_start(self):
        self.case = self.settings.str('case', 'af')
        self.deaths = 0
        self.last_food = False
        self.previous_food = -1
        self.done = False
        self.accepted = None
        self.started = _core.step_time()
        self.last_log = self.started
        self.activity = ScriptActivity(self.log)
        clock_start = _core.step_time()
        yield from execution.delay_ticks(20)
        self.log('ACCEPTANCE clock: 20 ticks in ' + str(_core.step_time() - clock_start) + ' ms')
        chat.command('infiniterun')
        if self.case == 'af':
            options = {'target': 'Guard', 'spot': 'Custom coordinates', 'coordinates': Tile(3209, 3379, 0), 'leash_radius': 12,
                       'food': 'Trout', 'food_withdraw': 1, 'solve_clues': False, 'use_special': False, 'loot': [],
                       'bank_common_junk': False, 'bank_teleport': 'Varrock', 'melee_style': 'minimum'}
            manifest = AUTO
        else:
            options = {'food_withdraw': 4, 'combat_style': 'melee', 'melee_style': 'minimum', 'loot': [],
                       'bank_common_junk': False, 'escape_tele': 'Camelot'}
            manifest = FIRE
        yield from self.activity.start(manifest, options)
        self.ready = True

    def on_death(self):
        self.deaths += 1

    def on_tick(self, tick):
        if not getattr(self, 'ready', False):
            return
        child = self.activity.child
        if self.accepted is not None or child is None or self.done:
            return
        food = child.food_count()
        if self.previous_food == 1 and food == 0 and not bank.is_open():
            self.last_food = True
            self.log('ACCEPTANCE last carried food consumed')
        self.previous_food = food
        trips = getattr(child, 'trips', 0) if self.case == 'af' else child.bank_trips
        anchor = child.anchor if self.case == 'af' else DEFAULT_MELEE_TILE
        here = game.tile()
        returned = here is not None and here.distance_to(anchor) <= 12 and trips >= 1 and food > 0
        if _core.step_time() - self.last_log >= 30000:
            self.last_log = _core.step_time()
            self.log('ACCEPTANCE progress ' + json.dumps({'case': self.case, 'kills': child.kills, 'trips': trips,
                      'food': food, 'last_food': self.last_food, 'tile': str(here), 'status': child.status}))
        passed = child.kills >= 2 and returned and self.last_food and self.deaths == 0
        if passed:
            self.accepted = {'case': self.case, 'name': game.my_name(), 'passed': True,
                             'kills': child.kills, 'trips': trips, 'last_food': self.last_food, 'deaths': self.deaths,
                             'cycle_ms': _core.step_time() - self.started, 'cycle_tile': str(here)}
            self.finish_child = child
            self.activity.interrupt('acceptance cycle complete; leaving combat before logout')
        elif self.deaths or _core.step_time() - self.started >= 3600000:
            self.done = True
            self.log('E2E_RESULT ' + json.dumps({'case': self.case, 'name': game.my_name(), 'passed': False,
                     'kills': child.kills, 'trips': trips, 'last_food': self.last_food, 'deaths': self.deaths}))
            stop_account()


    def loop(self):
        if self.accepted is not None and not self.done:
            child = self.finish_child
            deadline = self.started + self.accepted['cycle_ms'] + (480000 if self.case == 'fg' else 300000)
            safe = False
            traversal.last_outcome = ''
            if _core.step_time() < deadline:
                if self.case == 'fg':
                    sustain.set(child.eat_once)
                    safe = yield from child.leave_dungeon()
                    if safe:
                        safe = yield from traversal.walk_resilient(child.bank_tile, radius=3, attempts=4, timeout_ms=240000, log=self.log)
                    sustain.set(None)
                else:
                    safe = yield from traversal.walk_resilient(Tile(3183, 3436, 0), radius=3, attempts=4, timeout_ms=120000, log=self.log)
            if not safe and traversal.last_outcome == 'interrupted' and _core.step_time() < deadline and self.deaths == 0:
                self.log('ACCEPTANCE final bank return interrupted; retrying within its deadline')
                return 600
            calm = yield from execution.delay_until(lambda: not game.in_combat(), 15000)
            self.accepted['passed'] = bool(safe and calm and self.deaths == 0)
            self.accepted['deaths'] = self.deaths
            self.accepted['elapsed_ms'] = _core.step_time() - self.started
            self.accepted['tile'] = str(game.tile())
            self.log('E2E_RESULT ' + json.dumps(self.accepted))
            self.done = True
            stop_account()
            return 600
        if self.activity.outcome is not None and self.accepted is None and not self.done:
            self.done = True
            self.log('E2E_RESULT ' + json.dumps({'case': self.case, 'name': game.my_name(), 'passed': False,
                     'reason': self.activity.outcome.reason, 'deaths': self.deaths}))
            stop_account()
            return 600
        yield from self.activity.loop()
        return 600


BOT = define_bot(name='UpstreamCombat', create=Acceptance, settings_schema={'case': SettingDef('string', 'af')})

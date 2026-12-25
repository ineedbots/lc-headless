"""Run the real controller, then request a bank checkpoint after an earned silver chest."""
import json
import _core
from bots.shades_of_mortton.bot import ShadesOfMortton
from rs2004.settings import SettingsBag
from rs2004.catalogs.tasks import sustain
from seed_helpers import send


class Acceptance(ShadesOfMortton):
    def on_start(self):
        self.result_emitted = False
        self.case = self.settings.str('case', 'sh')
        prior_kills = self.settings.num('prior_kills', 0)
        self.force_bank = self.settings.bool('force_bank', False)
        self.prior_kills = prior_kills
        self.resume_verified = not self.force_bank
        if self.settings.bool('repair_crafting', False):
            yield from send('setstat crafting 90')
        self.started = _core.step_time()
        self.returning = False
        self.settings = SettingsBag({'prayer_potions': True, 'high_alchemy': False})
        yield from super().on_start()
        if prior_kills and not self.force_bank:
            assert inventory.count_by_id(3404) >= prior_kills, 'resume must retain the previously collected Fiyr remains'
        self._minigame.stats.kills = prior_kills
        if self.force_bank:
            self._needs_bank = True
        mark = _core.step_time()
        yield from execution.delay_ticks(20)
        self.log('ACCEPTANCE clock 20 ticks: ' + str(_core.step_time() - mark))

    def loop(self):
        if not self.returning and self.chests >= 1 and self.burns >= 1 and self.cycles >= 1:
            self.returning = True
            self._expedition = None
            self._needs_bank = True
            self._resupply_reason = 'acceptance restock checkpoint'
        yield from super().loop()
        if not self.resume_verified and self._expedition is not None and not self._needs_bank:
            assert self._supply.stock.get(3404, 0) >= self.prior_kills, 'resume must retain previously collected remains at bank'
            self.resume_verified = True
            self.log('ACCEPTANCE verified banked prior remains: ' + str(self.prior_kills))
        if self.returning and self._expedition is not None and not self._needs_bank:
            self.result_emitted = True
            self.log('E2E_RESULT ' + json.dumps({'case': self.case, 'name': game.my_name(), 'passed': True,
                     'burns': self.burns, 'chests': self.chests, 'kills': self._minigame.stats.kills,
                     'restocked': True, 'elapsed_ms': _core.step_time() - self.started}))
            yield from self._combat.stand_down()
            stop_account()
        return 600

    def request_finish(self, reason):
        # Request logout while the host is still processing loop(), before its stop decision is taken.
        self.on_stop(reason)

    def on_stop(self, reason=None):
        if not self.result_emitted:
            self.result_emitted = True
            self.log('E2E_RESULT ' + json.dumps({'case': self.case, 'name': game.my_name(), 'passed': False,
                     'reason': str(reason or 'script stopped'), 'status': self.status, 'activity': self.activity,
                     'cycles': self.cycles, 'burns': self.burns, 'chests': self.chests,
                     'kills': self._minigame.stats.kills}))
            stop_account()

        # Stop hooks are synchronous. The acceptance case logs out above; release its sustain hook here.
        sustain.set(None)


BOT = define_bot(name='UpstreamShades', create=Acceptance)

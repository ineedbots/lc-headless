"""Prepared final-step hard trail: earn Agility 15, then solve and bank rewards."""
import _core
from seed_helpers import send
from live_leveler import Acceptance
from bots.account_leveler.hard_clues import hard_clue_plan
from bots.account_leveler.manifests import manifest_for
from bots.account_leveler.supplies import game_supply_port, provision
from bots.account_leveler.planner import empty_memory
from rs2004.activity import ScriptActivity
from rs2004.traversal import traversal


class HardAcceptance(Acceptance):
    def on_start(self):
        self.prerequisite = None
        self.trail_started = False
        self.completed_trails = 0
        if self.settings.bool('repair_prepared_access', False):
            yield from send('setvar death_map 8')
            yield from send('setvar troll_quest 50')
            yield from send('setvar troll_told 1')
        if self.settings.bool('resume', False):
            self.case = 'cl'
            self.started = _core.step_time()
            self.done = False
            self.activity = ScriptActivity(self.log)
            self.memory = empty_memory()
            self.prerequisite = {'xp_gained': self.settings.num('prior_xp_gain', 0)}
            start = _core.step_time()
            yield from execution.delay_ticks(20)
            self.log('ACCEPTANCE resumed clock 20 ticks: ' + str(_core.step_time() - start))
            assert skills.level('agility') >= 15, 'resume requires previously earned Agility'
            return
        yield from super().on_start()

    def report(self, evidence):
        if not self.trail_started:
            self.prerequisite = evidence
            return
        super().report(evidence)

    def loop(self):
        if self.prerequisite is None:
            assert _core.step_time() - self.started < 600000, 'hard trail skill prerequisite deadline'
            yield from super().loop()
            return 600
        if not self.trail_started:
            self.trail_started = True
            self.trail_started_at = _core.step_time()
            opened = yield from game_supply_port(self.log).bank()
            assert opened, 'post-training bank'
            ready = yield from bank.wait_ready()
            assert ready, 'post-training supplies'
            s = self.snapshot()
            assert s.quests.get('Lost City'), 'prepared Lost City flag'
            assert s.levels.get('agility') >= 15, 'earned clue skill'
            plan = hard_clue_plan(s, self.memory, lambda: 0)
            assert plan.script == 'AutoFighter' and plan.objective == 'hard-clues', 'resume prepared hard trail'
            yield from provision(plan, game_supply_port(self.log))
            yield from self.activity.start(manifest_for(plan.script), {key: value for key, value in plan.settings.items()})
            child = self.activity.child
            child.solve_clue.host.retry_abandoned = False
            child.solve_clue.host.discard_abandoned = False
        child = self.activity.child
        assert self.activity.outcome is None, 'hard trail activity interrupted'
        if child is not None and child.clues_solved >= 1 and not child.solve_clue.restoring:
            self.completed_trails = child.clues_solved
            self.reward_bank_started_at = _core.step_time()
            self.activity.stop()
        if self.completed_trails >= 1:
            assert _core.step_time() - self.reward_bank_started_at < 600000, 'reward bank deadline'
            traversal.last_outcome = ''
            opened = yield from game_supply_port(self.log).bank()
            if not opened and traversal.last_outcome == 'interrupted':
                self.log('ACCEPTANCE reward bank interrupted; retrying within its deadline')
                return 600
            assert opened, 'reward bank'
            ready = yield from bank.wait_ready()
            assert ready, 'reward bank ready'
            yield from bank.deposit_inventory()
            yield from bank.close()
            self.report({'completed_trails': self.completed_trails, 'prerequisite_level': skills.level('agility'),
                         'xp_gained': self.prerequisite['xp_gained'], 'prepared_prior_steps': 5})
            return 600
        assert _core.step_time() - self.trail_started_at < 1800000, 'hard trail completion/restoration deadline'
        yield from self.activity.loop()
        return 600


BOT = define_bot(name='UpstreamLeveler', create=HardAcceptance, settings_schema={
    'case': SettingDef('string', 'cl'), 'maker': SettingDef('string', ''),
    'repair_prepared_access': SettingDef('boolean', False),
    'resume': SettingDef('boolean', False), 'prior_xp_gain': SettingDef('number', 0)})

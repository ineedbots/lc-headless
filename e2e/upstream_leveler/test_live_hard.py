"""Exercise the real acceptance controller with deterministic clock and bank ports."""

import ast
from pathlib import Path
from types import SimpleNamespace
import unittest


def done(value=None):
    return value
    yield


def run(generator):
    while True:
        try:
            next(generator)
        except StopIteration as result:
            return result.value


class Base:
    def loop(self):
        self.base_calls += 1
        return 600
        yield

    def report(self, evidence):
        self.reports.append(evidence)


class HardDeadlineTests(unittest.TestCase):
    def controller(self, now, solved=0, restoring=False):
        source = Path(__file__).parent / 'scripts/live_hard.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'HardAcceptance')
        self.actions = []
        child = SimpleNamespace(clues_solved=solved, solve_clue=SimpleNamespace(restoring=restoring))

        def activity_loop():
            self.actions.append('activity')
            yield from done()

        namespace = {
            'Acceptance': Base,
            '_core': SimpleNamespace(step_time=lambda: now),
            'skills': SimpleNamespace(level=lambda name: 15),
            'traversal': SimpleNamespace(last_outcome=''),
            'game_supply_port': lambda log: SimpleNamespace(bank=lambda: done(True)),
            'bank': SimpleNamespace(wait_ready=lambda: done(True),
                                    deposit_inventory=lambda: self.action('deposit'),
                                    close=lambda: self.action('close')),
        }
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        bot = namespace['HardAcceptance']()
        bot.started = 0
        bot.trail_started = True
        bot.completed_trails = 0
        bot.trail_started_at = 1_000_000
        bot.prerequisite = {'xp_gained': 200}
        bot.activity = SimpleNamespace(child=child, outcome=None, loop=activity_loop,
                                       stop=lambda: self.actions.append('stop'))
        bot.log = lambda message: None
        bot.base_calls = 0
        bot.reports = []
        return bot

    def action(self, name):
        self.actions.append(name)
        yield from done()

    def test_completed_trail_banks_and_reports_after_the_old_shared_deadline(self):
        bot = self.controller(2_000_000, solved=1)
        self.assertEqual(run(bot.loop()), 600)
        self.assertEqual(self.actions, ['stop', 'deposit', 'close'])
        self.assertEqual(bot.reports[0]['completed_trails'], 1)

    def test_fulfilled_success_is_not_discarded_at_the_next_deadline_poll(self):
        bot = self.controller(2_800_001, solved=1)
        run(bot.loop())
        self.assertEqual(len(bot.reports), 1)

    def test_restoration_must_finish_and_remains_bounded(self):
        bot = self.controller(2_000_000, solved=1, restoring=True)
        run(bot.loop())
        self.assertEqual(self.actions, ['activity'])
        self.assertEqual(bot.reports, [])
        bot = self.controller(2_800_001, solved=1, restoring=True)
        with self.assertRaisesRegex(AssertionError, 'completion/restoration deadline'):
            run(bot.loop())

    def test_skill_preparation_has_its_own_deadline(self):
        bot = self.controller(600_001)
        bot.prerequisite = None
        with self.assertRaisesRegex(AssertionError, 'skill prerequisite deadline'):
            run(bot.loop())
        self.assertEqual(bot.base_calls, 0)

    def test_random_event_during_reward_bank_resumes_without_a_child(self):
        bot = self.controller(2_000_000, solved=1)

        def stop():
            self.actions.append('stop')
            bot.activity.child = None

        def interrupted_bank():
            yield 'walking to bank'
            return True

        bot.activity.stop = stop
        namespace = bot.loop.__globals__
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=interrupted_bank)
        interrupted = bot.loop()
        self.assertEqual(next(interrupted), 'walking to bank')
        self.assertIsNone(bot.activity.child)
        self.assertEqual(bot.completed_trails, 1)
        interrupted.close()
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=lambda: done(True))
        self.assertEqual(run(bot.loop()), 600)
        self.assertEqual(self.actions, ['stop', 'deposit', 'close'])
        self.assertEqual(bot.reports[0]['completed_trails'], 1)

    def test_interrupted_false_bank_return_retries_completed_trail(self):
        bot = self.controller(2_000_000, solved=1)
        namespace = bot.loop.__globals__

        def interrupted_bank():
            namespace['traversal'].last_outcome = 'interrupted'
            yield from done(False)

        bot.activity.stop = lambda: setattr(bot.activity, 'child', None)
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=interrupted_bank)
        self.assertEqual(run(bot.loop()), 600)
        self.assertEqual(bot.completed_trails, 1)
        self.assertEqual(bot.reports, [])
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=lambda: done(True))
        run(bot.loop())
        self.assertEqual(len(bot.reports), 1)

    def test_interrupted_bank_retry_has_a_persistent_deadline(self):
        bot = self.controller(2_000_000, solved=1)
        namespace = bot.loop.__globals__

        def interrupted_bank():
            namespace['traversal'].last_outcome = 'interrupted'
            yield from done(False)

        bot.activity.stop = lambda: setattr(bot.activity, 'child', None)
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=interrupted_bank)
        run(bot.loop())
        namespace['_core'].step_time = lambda: 2_600_000
        with self.assertRaisesRegex(AssertionError, 'reward bank deadline'):
            run(bot.loop())

    def test_unrelated_bank_failure_is_not_hidden_by_an_old_interruption(self):
        bot = self.controller(2_000_000, solved=1)
        namespace = bot.loop.__globals__
        namespace['traversal'].last_outcome = 'interrupted'
        namespace['game_supply_port'] = lambda log: SimpleNamespace(bank=lambda: done(False))
        with self.assertRaisesRegex(AssertionError, 'reward bank'):
            run(bot.loop())


if __name__ == '__main__':
    unittest.main()

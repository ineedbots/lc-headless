"""Exercise final combat acceptance recovery without a live server."""
import ast
import json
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


class FinalReturnTests(unittest.TestCase):
    def controller(self, case='af'):
        source = Path(__file__).parent / 'scripts/live_fighters.py'
        tree = ast.parse(source.read_text(encoding='utf-8'))
        node = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == 'Acceptance')
        self.now = 1000
        self.logs = []
        self.stops = []
        self.sustain = []
        namespace = {
            'LoopingBot': object, 'json': json,
            '_core': SimpleNamespace(step_time=lambda: self.now),
            'traversal': SimpleNamespace(last_outcome='', walk_resilient=lambda *a, **k: done(True)),
            'execution': SimpleNamespace(delay_until=lambda condition, timeout: done(condition())),
            'game': SimpleNamespace(in_combat=lambda: False, tile=lambda: 'bank'),
            'Tile': lambda *a: a,
            'sustain': SimpleNamespace(set=self.sustain.append),
            'stop_account': lambda: self.stops.append(True),
        }
        exec(compile(ast.Module(body=[node], type_ignores=[]), str(source), 'exec'), namespace)
        bot = namespace['Acceptance']()
        bot.case = case
        bot.started = 0
        bot.done = False
        bot.deaths = 0
        bot.accepted = {'passed': True, 'kills': 11, 'cycle_ms': 1000}
        bot.finish_child = SimpleNamespace(leave_dungeon=lambda: done(True), bank_tile='bank', eat_once='eat')
        bot.log = self.logs.append
        return bot, namespace

    def interrupted_walk(self, namespace):
        def walk(*args, **kwargs):
            namespace['traversal'].last_outcome = 'interrupted'
            yield from done(False)
        return walk

    def test_interrupted_final_walk_retries_without_discarding_cycle(self):
        for case in ['af', 'fg']:
            with self.subTest(case=case):
                bot, namespace = self.controller(case)
                namespace['traversal'].walk_resilient = self.interrupted_walk(namespace)
                self.assertEqual(run(bot.loop()), 600)
                self.assertFalse(bot.done)
                self.assertEqual(self.stops, [])
                self.assertEqual(bot.accepted['kills'], 11)
                namespace['traversal'].walk_resilient = lambda *a, **k: done(True)
                run(bot.loop())
                self.assertTrue(bot.done)
                self.assertTrue(bot.accepted['passed'])
                self.assertEqual(len(self.stops), 1)
                if case == 'fg':
                    self.assertIsNone(self.sustain[-1])

    def test_interruption_deadline_survives_generator_cancellation(self):
        bot, namespace = self.controller()

        def cancelled_walk(*args, **kwargs):
            yield 'walking'
            return True

        namespace['traversal'].walk_resilient = cancelled_walk
        pending = bot.loop()
        self.assertEqual(next(pending), 'walking')
        pending.close()
        self.now = 301000
        run(bot.loop())
        self.assertTrue(bot.done)
        self.assertFalse(bot.accepted['passed'])

    def test_unrelated_walk_failure_is_not_retried(self):
        bot, namespace = self.controller()
        namespace['traversal'].last_outcome = 'interrupted'
        namespace['traversal'].walk_resilient = lambda *a, **k: done(False)
        run(bot.loop())
        self.assertTrue(bot.done)
        self.assertFalse(bot.accepted['passed'])

    def test_death_remains_a_failed_acceptance(self):
        bot, namespace = self.controller()
        bot.deaths = 1
        run(bot.loop())
        self.assertFalse(bot.accepted['passed'])


if __name__ == '__main__':
    unittest.main()

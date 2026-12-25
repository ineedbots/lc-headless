"""Exercise the acceptance stop hook without importing the embedded game runtime."""
import ast
import json
from pathlib import Path
from types import SimpleNamespace
import unittest


class StopHookTests(unittest.TestCase):
    def hook(self):
        source = ast.parse((Path(__file__).parent / 'scripts/live_shades.py').read_text(encoding='utf-8'))
        acceptance = next(node for node in source.body if isinstance(node, ast.ClassDef) and node.name == 'Acceptance')
        hook = next(node for node in acceptance.body if isinstance(node, ast.FunctionDef) and node.name == 'on_stop')
        request = next(node for node in acceptance.body if isinstance(node, ast.FunctionDef) and node.name == 'request_finish')
        module = ast.Module(body=[hook, request], type_ignores=[])
        self.events = []
        scope = {'json': json, 'game': SimpleNamespace(my_name=lambda: 'Scratch'),
                 'stop_account': lambda: self.events.append('logout'),
                 'sustain': SimpleNamespace(set=lambda value: self.events.append(('sustain', value)))}
        exec(compile(ast.fix_missing_locations(module), 'live_shades.py', 'exec'), scope)
        self.logs = []
        self.bot = SimpleNamespace(result_emitted=False, case='pr', status='Preparing', activity='prepare',
                                   cycles=0, burns=0, chests=0,
                                   _minigame=SimpleNamespace(stats=SimpleNamespace(kills=0)), log=self.logs.append)
        self.bot.on_stop = lambda reason: scope['on_stop'](self.bot, reason)
        self.request_finish = scope['request_finish']
        return scope['on_stop']

    def test_finish_requests_logout_before_the_host_stops_the_script(self):
        self.hook()
        self.assertIsNone(self.request_finish(self.bot, 'chest route failed'))
        self.assertEqual(self.events, ['logout', ('sustain', None)])
        self.assertEqual(json.loads(self.logs[0].split('E2E_RESULT ', 1)[1])['reason'], 'chest route failed')

    def test_failed_controller_reports_and_logs_out_synchronously_once(self):
        hook = self.hook()
        self.assertIsNone(hook(self.bot, 'missing supplies'))
        result = json.loads(self.logs[0].split('E2E_RESULT ', 1)[1])
        self.assertFalse(result['passed'])
        self.assertEqual(result['reason'], 'missing supplies')
        self.assertEqual(self.events, ['logout', ('sustain', None)])
        hook(self.bot, 'duplicate stop')
        self.assertEqual(len(self.logs), 1)

    def test_successful_case_does_not_emit_a_failed_result_on_stop(self):
        hook = self.hook()
        self.bot.result_emitted = True
        self.assertIsNone(hook(self.bot, 'finished'))
        self.assertEqual(self.logs, [])
        self.assertEqual(self.events, [('sustain', None)])


if __name__ == '__main__':
    unittest.main()

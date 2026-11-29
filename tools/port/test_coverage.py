"""CPython regressions for the export audit: python -I tools/port/test_coverage.py."""

import contextlib
import importlib.util
import io
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.dont_write_bytecode = True
spec = importlib.util.spec_from_file_location('port_coverage', Path(__file__).with_name('coverage.py'))
coverage = importlib.util.module_from_spec(spec)
spec.loader.exec_module(coverage)


class CoverageTests(unittest.TestCase):
    def test_native_replacement_does_not_hide_new_exports(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'src/bot/event/webwalk/PathFinder.ts'
            source.parent.mkdir(parents=True)
            source.write_text('export class PathFinder {}\nexport function futureUnportedRoute() {}\n')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                missing = coverage.check_modules(folder, set(), ['event/webwalk'])
            self.assertEqual(missing, 1)
            self.assertIn('futureUnportedRoute', output.getvalue())
            self.assertNotIn('missing PathFinder', output.getvalue())

    def test_all_checks_every_surface_and_propagates_missing(self):
        with patch.object(coverage.os.path, 'isfile', return_value=True), \
                patch.object(coverage, 'haystack', return_value=set()), \
                patch.object(coverage, 'check_dts', return_value=0) as dts, \
                patch.object(coverage, 'check_modules', return_value=1) as modules, \
                patch.object(coverage, 'check_bots', return_value=0) as bots, \
                patch.object(coverage, 'check_bot_presence', return_value=0) as presence, \
                contextlib.redirect_stdout(io.StringIO()):
            self.assertEqual(coverage.main(['coverage.py', 'upstream', '--all']), 1)
            dts.assert_called_once()
            modules.assert_called_once_with('upstream', set(), ['api', 'event', 'runtime', 'data'])
            bots.assert_called_once()
            presence.assert_called_once()

    def test_bot_presence_requires_registration_and_follows_reexports(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            entry = root / 'entry.py'
            target = root / 'scripts/bots/demo.py'
            target.parent.mkdir(parents=True)
            entry.write_text('from bots.demo import BOT\n')
            target.write_text("BOT = define_bot(name='Demo', create=Demo)\n")
            with patch.object(coverage, 'ROOT', folder):
                self.assertTrue(coverage.bot_definition(entry))
                target.write_text("BOT = define_bot(name='Demo')\n")
                self.assertFalse(coverage.bot_definition(entry))
                target.write_text('from bots.demo import BOT\n')
                self.assertFalse(coverage.bot_definition(entry))
                target.unlink()
                self.assertFalse(coverage.bot_definition(entry))

    def test_new_bot_or_missing_entrypoint_fails_presence(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / 'src/bot/scripts/NewBot').mkdir(parents=True)
            row = {'upstream': 'NewBot', 'entrypoints': ['scripts/bots/absent.py']}
            with patch.object(coverage.json, 'load', return_value={'bots': []}), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(coverage.check_bot_presence(folder), 1)
            with patch.object(coverage.json, 'load', return_value={'bots': [row]}), \
                    contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(coverage.check_bot_presence(folder), 1)

    def test_browser_exclusion_does_not_hide_gameplay_or_other_settings(self):
        self.assertTrue(coverage.left_out('event/webwalk/NavWorkerClient.ts'))
        self.assertFalse(coverage.left_out('event/webwalk/PathFinder.ts', 'futureRoute'))
        self.assertTrue(coverage.left_out('index.d.ts', 'SettingsStore.isUrlOverride'))
        self.assertFalse(coverage.left_out('index.d.ts', 'OtherStore.isUrlOverride'))
        self.assertFalse(coverage.left_out('api/namedEntries.ts', 'futureGameplay'))

    def test_url_override_exclusion_is_qualified_by_owner(self):
        with tempfile.TemporaryDirectory() as folder:
            source = Path(folder) / 'packages/rs2b0t-api/index.d.ts'
            source.parent.mkdir(parents=True)
            source.write_text('export class SettingsStore {\n    isUrlOverride(): boolean;\n}\n'
                              'export class OtherStore {\n    isUrlOverride(): boolean;\n}\n')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                missing = coverage.check_dts(folder, {'SettingsStore', 'OtherStore'})
            self.assertEqual(missing, 1)
            self.assertIn('OtherStore.isUrlOverride', output.getvalue())
            self.assertNotIn('SettingsStore.isUrlOverride', output.getvalue())

    def test_missing_anchor_fails_the_audit(self):
        row = {'module': 'test.ts', 'exports': ['Test'], 'implementation': 'missing.py', 'anchor': 'absent'}
        with patch.object(coverage.json, 'load', return_value=[row]), \
                patch('builtins.open', unittest.mock.mock_open(read_data='other code')):
            with self.assertRaisesRegex(ValueError, 'missing port anchor'):
                coverage.replacements()

    def test_invalid_path_cannot_report_success(self):
        with tempfile.TemporaryDirectory() as folder:
            with self.assertRaisesRegex(ValueError, 'does not exist'):
                coverage.check_modules(folder, set(), ['--typo'])


if __name__ == '__main__':
    unittest.main()

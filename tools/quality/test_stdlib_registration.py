"""Exercise actual CMake spec discovery without compiling the application."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[2]


@unittest.skipUnless(shutil.which('cmake') and shutil.which('ninja'), 'CMake and Ninja required')
class StdlibRegistrationTests(unittest.TestCase):
    def test_build_rediscovers_added_and_removed_files_and_preserves_scopes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            source = root / 'source'
            build = root / 'build'
            source.mkdir()
            # No compiler/dependencies needed: only test the registration generator.
            (source / 'CMakeLists.txt').write_text(
                'cmake_minimum_required(VERSION 3.25)\nproject(Discovery NONE)\n'
                'function(target_include_directories)\nendfunction()\n'
                f'include("{(ROOT / "cmake/StdlibSpecs.cmake").as_posix()}")\n', encoding='utf-8')
            paths = ['test_same.py', 'rs2b0t/test_same.py', 'rs2b0t/quests/test_same.py',
                     'rs2b0t/slow/test_same.py', 'rs2b0t/nav/test_same.py',
                     'rs2b0t/nav/test_account_leveler_cache.py',
                     'rs2b0t/test_account_leveler_integration.py',
                     'rs2b0t/test_account_leveler_members_combat.py']
            for name in paths:
                file = source / 'tests/Stdlib' / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_text('# registration only\n', encoding='utf-8')

            def run(*args):
                subprocess.run(['cmake', *map(str, args)], check=True, capture_output=True, text=True)

            run('-S', source, '-B', build, '-G', 'Ninja')
            cases = (build / 'generated/StdlibSpecs.inc').read_text()
            self.assertEqual(cases.count('TEST_CASE('), 4)
            self.assertIn('Python spec: rs2b0t/quests/test_same.py', cases)
            self.assertIn('"[.][Slow][PortedSpec]"', cases)
            self.assertIn('1h', cases)
            self.assertNotIn('Python spec: rs2b0t/test_account_leveler_integration.py', cases)
            self.assertNotIn('Python spec: rs2b0t/test_account_leveler_members_combat.py', cases)
            walkers = (build / 'generated/WalkerSpecs.inc').read_text()
            self.assertEqual(walkers, 'WALKER_DATA_SPEC("test_same.py")\n')
            probe = source / 'tests/Stdlib/rs2b0t/test_added.py'
            probe.write_text('# added\n', encoding='utf-8')
            run('--build', build)
            self.assertIn('Python spec: rs2b0t/test_added.py',
                          (build / 'generated/StdlibSpecs.inc').read_text())
            probe.unlink()
            run('--build', build)
            self.assertEqual(cases, (build / 'generated/StdlibSpecs.inc').read_text())


if __name__ == '__main__':
    unittest.main()

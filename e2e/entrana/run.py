"""Generic webwalker acceptance for Entrana's ferry and equipment restriction."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness


SUITE = {'name': 'entrana', 'prefix': 'ent', 'members': True,
         'cases': {'g': 'roundtrip', 'p': 'carried-weapon', 'w': 'worn-weapon', 'i': 'ice-gloves'},
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

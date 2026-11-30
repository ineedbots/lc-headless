"""P5 production and travel acceptance on fresh local-289 characters."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-production', 'prefix': 'p5', 'members': True,
         'cases': {'sc': 'Chainbody', 'sw': 'Warhammer', 'fs': 'String', 'fc': 'CutString',
                   'pl': 'Planks', 'gf': 'Fruit', 'lw': 'Law'},
         'entry': 'live_production.py', 'bot_name': 'UpstreamProduction',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'case': case}}

if __name__ == '__main__':
    if '--recovery-only' in sys.argv:
        sys.argv.remove('--recovery-only')
        SUITE = dict(SUITE, name='upstream-production-recovery', prefix='p5r', cases={'pl': 'Planks', 'gf': 'Fruit'})
    sys.exit(harness.main(SUITE))

"""P4 normal-tick fighter acceptance on isolated revision-289 accounts."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-combat', 'prefix': 'p4', 'members': True,
         'cases': {'af': 'AutoFighter', 'fg': 'FireGiant'}, 'entry': 'live_fighters.py', 'bot_name': 'UpstreamCombat',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'case': case}}
if __name__ == '__main__':
    if '--fire-only' in sys.argv:
        sys.argv.remove('--fire-only')
        SUITE = dict(SUITE, name='upstream-combat-fire', cases={'fg': 'FireGiant'}, prefix='p4f')
    sys.exit(harness.main(SUITE))

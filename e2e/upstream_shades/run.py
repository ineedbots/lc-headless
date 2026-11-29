"""Normal-tick P8 self-supplied Mort'ton expedition."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-shades', 'prefix': 'p8', 'members': True, 'world': 1,
         'cases': {'sh': 'Shades'}, 'entry': 'live_shades.py', 'bot_name': 'UpstreamShades',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

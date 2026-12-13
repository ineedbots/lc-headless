"""Local 289 acceptance for the standalone TickWoodcutter."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'tick-woodcutter', 'prefix': 'wc', 'members': True,
         'cases': {'dp': 'Drop', 'bk': 'Bank'},
         'entry': 'live_woodcut.py', 'bot_name': 'LiveWoodcut',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'bank': case == 'bk'}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

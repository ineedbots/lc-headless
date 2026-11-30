"""P7 prepared normal-tick AccountLeveler acceptance."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-leveler', 'prefix': 'p7', 'members': True, 'world': 1,
         'cases': {'hi': 'HighLevel', 'cl': 'CluePrerequisite', 'cr': 'Crowd', 'ca': 'NeighborA', 'cb': 'NeighborB', 'mk': 'Maker', 'by': 'Buyer'},
         'partners': [('cr', 'ca', 'cb'), ('mk', 'by')], 'entry': 'live_leveler.py', 'bot_name': 'UpstreamLeveler',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'case': case, 'maker': prefix + 'mk'}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

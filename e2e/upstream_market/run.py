"""P6 paired scratch market acceptance."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-market', 'prefix': 'p6', 'members': True,
         'cases': {'mk': 'Maker', 'dp': 'Dumper', 'sm': 'SetMaker', 'by': 'SetBuyer'}, 'partners': [('mk', 'dp'), ('sm', 'by')],
         'entry': 'live_market.py', 'bot_name': 'UpstreamMarket',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'case': case, 'maker': prefix + ('sm' if case in ['sm', 'by'] else 'mk'),
                                         'customer': prefix + ('by' if case in ['sm', 'by'] else 'dp')}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

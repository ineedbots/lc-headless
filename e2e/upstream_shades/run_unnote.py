"""Isolate native Razmire noted buyback from the full expedition."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-shades-unnote', 'prefix': 'p8u', 'members': True, 'world': 1,
         'cases': {'tu': 'TemporaryUnnote'}, 'entry': 'live_unnote.py', 'bot_name': 'UpstreamUnnote',
         'scripts': Path(__file__).resolve().parent / 'scripts', 'settings': lambda case, prefix: {'case': case}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

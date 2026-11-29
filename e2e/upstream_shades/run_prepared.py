"""Self-supplied expedition starting with carried raw supplies in Mort'ton."""
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'upstream-shades-prepared', 'prefix': 'p8p', 'members': True, 'world': 1,
         'cases': {'pr': 'PreparedExpedition'}, 'entry': 'live_shades.py', 'bot_name': 'UpstreamShades',
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {'case': case}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

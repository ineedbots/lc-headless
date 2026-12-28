"""Revision 291 smoke checks, or one existing Cook's Assistant bot flow."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

SUITE = {'name': 'revision291', 'revision': 291, 'prefix': 'r', 'members': True,
         'cases': {'smoke': 'protocol, transforms and interactions'},
         'scripts': Path(__file__).resolve().parent / 'scripts', 'entry': 'smoke.py',
         'settings': lambda case, prefix: {}, 'fetch_crcs': True, 'random_events': False}

if __name__ == '__main__':
    if '--quest' in sys.argv:
        sys.argv.remove('--quest')
        SUITE = dict(SUITE, name='revision291-cook', prefix='rq', cases={'cook': "Cook's Assistant"},
                     entry='live_quester.py', bot_name='AIOQuester', random_events=True,
                     settings=lambda case, prefix: {'quests': ['cook'], 'food': 'Lobster', 'verbose': True,
                                                  'loadout': '', 'e2e_case': 'cook', 'e2e_expected_qp': 1,
                                                  'e2e_infinite_run': False})
    sys.exit(harness.main(SUITE))

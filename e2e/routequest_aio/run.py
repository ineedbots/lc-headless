"""Run In Search of the Myreque on its own fresh scratch account."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness

CASES = {'rq': 'routequest'}


def account_settings(case, prefix):
    return {'quests': ['routequest'], 'food': 'Lobster', 'verbose': True, 'loadout': '',
            'e2e_expected_qp': 7}


SUITE = {'name': 'routequest_aio', 'prefix': 'rqa', 'members': True, 'cases': CASES,
         'scripts': Path(__file__).resolve().parent / 'scripts', 'settings': account_settings,
         'seed_settings': lambda case: {'kind': case, 'target': 'routequest'}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

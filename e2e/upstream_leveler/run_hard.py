"""Resume a prepared final hard-clue step after earning its missing skill."""
import sys
from run import SUITE, harness

HARD = dict(SUITE, name='upstream-leveler-hard', prefix='p7h',
            cases={'cl': 'HardTrail'}, partners=[], entry='live_hard.py',
            seed_settings=lambda case: {'kind': 'ht'})

if __name__ == '__main__':
    sys.exit(harness.main(HARD))

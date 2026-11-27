"""Narrow navigation acceptance on fresh local revision-289 characters."""

from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import harness


SUITE = {'name': 'navigation', 'prefix': 'nav', 'members': True,
         'cases': {'gd': 'guild', 'ag': 'agility'},
         'scripts': Path(__file__).resolve().parent / 'scripts',
         'settings': lambda case, prefix: {}}

if __name__ == '__main__':
    sys.exit(harness.main(SUITE))

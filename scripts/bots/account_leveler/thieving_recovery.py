"""Ardougne pickpocket progression from rs2b0t 8210032 (MIT)."""

from bots.account_leveler.record import Record
from rs2004.catalogs.thieving import required_thieving, target_spot

KNIGHT = 'Knight of Ardougne'
STAGES = ['Man', 'Farmer', 'Warrior woman', 'Guard', KNIGHT]
THIEVING_MILESTONES = [required_thieving(target) for target in STAGES[1:]]


def pickpocket_plan(s, objective, requested=None):
    target = requested or ([name for name in reversed(STAGES) if required_thieving(name) <= s.levels.get('thieving')] or ['Man'])[0]
    return Record({'id': 'pickpocket-' + target.lower().replace(' ', '-'), 'label': 'Pickpocket ' + target,
                   'script': 'ArdyThiever', 'objective': objective,
                   'settings': {'thieve_target': target, 'solve_clues': False},
                   'travel': target_spot(target).anchor, 'needs': []})

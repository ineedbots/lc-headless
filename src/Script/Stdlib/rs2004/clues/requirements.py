"""Clue prerequisites adapted from rs2b0t's requirements.ts (MIT)."""

from rs2004.clues.data import CLUE_DB, CLUE_GATES, TALK_ANCHORS
from rs2004.walkgeom import wilderness_level_at


def clue_requirements(id):
    clue = CLUE_DB.get(id, {})
    coord = clue.get('coord') or TALK_ANCHORS.get(id)
    quests = [CLUE_GATES[id]['quest']] if id in CLUE_GATES else []
    skills = {}
    if id in [3532, 3534, 3536]:
        quests.append('Legends Quest')
    if id == 3522:
        quests.append('Biohazard')
    if id in [3526, 3528]:
        skills['agility'] = 15
    return {'quests': quests, 'skills': skills, 'wilderness': coord is not None and wilderness_level_at(coord) > 0}


def missing_clue_requirements(id, state):
    needs = clue_requirements(id)
    return {'quests': [q for q in needs['quests'] if not state.get('quests', {}).get(q)],
            'skills': {s: level for s, level in needs['skills'].items() if state.get('levels', {}).get(s, 1) < level}}

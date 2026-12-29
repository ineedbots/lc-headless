"""Clue prerequisites adapted from rs2b0t's requirements.ts (MIT)."""

from rs2004.clues.data import CLUE_DB, CLUE_GATES, TALK_ANCHORS, meets_clue_quest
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
    if id == 2805:
        skills['agility'] = 10
    if id in [3526, 3528]:
        skills['agility'] = 15
    return {'quests': quests, 'skills': skills, 'wilderness': coord is not None and wilderness_level_at(coord) > 0}


def quest_snapshot(rows):
    return {'quests': {row.name: row.status == 'complete' for row in rows},
            'in_progress_quests': [row.name for row in rows if row.status == 'in_progress']}


def has_clue_quest(id, quest, state):
    if state.get('quests', {}).get(quest):
        return True
    status = 'in_progress' if quest in (state.get('in_progress_quests') or []) else 'not_started'
    return meets_clue_quest(id, quest, status)


def missing_clue_requirements(id, state):
    needs = clue_requirements(id)
    return {'quests': [q for q in needs['quests'] if not has_clue_quest(id, q, state)],
            'skills': {s: level for s, level in needs['skills'].items() if state.get('levels', {}).get(s, 1) < level}}

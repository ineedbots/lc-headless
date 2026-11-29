"""Banked trail priority and requirement preparation for the hard-clue objective."""

from bots.account_leveler.record import Record
from bots.account_leveler.types import stock_of
from rs2004.clues.data import CLUE_DB, CASKET_IDS
from rs2004.clues.requirements import clue_requirements, missing_clue_requirements
from rs2004.quests.data import QUESTS, quest_record

HARD_CLUE_OBJECTIVE = 'hard-clues'
HARD_CLUE_FARM = 'hard-clue-hellhounds'


def owned_clue_id(stock, eligible=None):
    for clue_id in list(CLUE_DB.keys()) + list(CASKET_IDS.keys()):
        if stock.get('#' + str(clue_id), 0) > 0 and (eligible is None or eligible(clue_id)):
            return clue_id
    return None


def train(s, levels, memory, random):
    from bots.account_leveler.methods import method_for
    for skill, level in levels.items():
        if s.levels.get(skill, 1) >= level:
            continue
        if skill in ['attack', 'strength', 'defence']:
            original = skill
            skill = min(['attack', 'strength', 'defence'], key=lambda name: s.levels.get(name, 1))
            milestones = [5, 20, 30, 40, 60]
            next_level = [value for value in milestones if value > s.levels.get(skill, 1)]
            level = min(level, next_level[0] if next_level else level)
        snapshot = Record(s._fields)
        snapshot.target = level
        snapshot.allow_quests = True
        plan = method_for(snapshot, skill, memory, random)
        if not plan:
            return Record({'reason': 'No supported training method for ' + skill + ' ' + str(level)})
        if not plan.quest and not plan.prerequisite_levels:
            plan.prerequisite_levels = Record({skill: level})
        plan.objective = HARD_CLUE_OBJECTIVE
        if plan.script == 'AutoFighter':
            plan.settings['solve_clues'] = False
        return plan
    return None


def prepare_quest(s, quest, memory, random, chain=None):
    from bots.account_leveler.methods import quest_plan
    if quest is None:
        return Record({'reason': 'Clue prerequisite quest is not supported'})
    if s.quests.get(quest.name):
        return None
    chain = chain or []
    if quest.id in chain:
        return Record({'reason': 'Quest prerequisite cycle: ' + quest.id})
    if not s.wilderness and quest.id == 'crest':
        return Record({'reason': quest.name + ' requires the Wilderness'})
    if any([until > s.now and (key == 'quest-' + quest.id or key.startswith('quest-' + quest.id + '-')) for key, until in memory.cooldowns.items()]):
        return Record({'reason': quest.name + ' is cooling down'})
    training = train(s, {req.skill: req.level for req in quest.requirements.skills or []}, memory, random)
    if training:
        return training
    for needed in quest.requirements.quests or []:
        candidate = next_quest(needed)
        plan = prepare_quest(s, candidate, memory, random, chain + [quest.id])
        if plan:
            return plan
    points = s.quest_points
    if points is None:
        points = sum([candidate.quest_points for candidate in QUESTS if s.quests.get(candidate.name)])
    if points < (quest.requirements.min_quest_points or 0):
        for candidate in QUESTS:
            if candidate.id == quest.id or candidate.id in chain or s.quests.get(candidate.name) or (candidate.requirements.min_quest_points or 0) > points:
                continue
            plan = prepare_quest(s, candidate, memory, random, chain + [quest.id])
            if plan and plan.script:
                return plan
        return Record({'reason': 'No supported quest can supply the quest points for ' + quest.name})
    return quest_plan(s, HARD_CLUE_OBJECTIVE, quest.id, quest.name, True)


def next_quest(key):
    for quest in QUESTS:
        if quest.id == key or quest.name == key:
            return quest
    return None


def clue_activity(s, clue_id=None, abandon=False):
    from bots.account_leveler.equipment import melee_equipment
    weapon = next_owned(s, ['Dragon dagger(p)', 'Dragon dagger', 'Dragon longsword']) or 'Dragon dagger'
    anti = next_owned(s, ['Superantipoison(4)', 'Superantipoison(3)', 'Superantipoison(2)', 'Superantipoison(1)']) or 'Superantipoison(3)'
    needs = melee_equipment(s)[1:] + [Record({'item': weapon, 'count': 1, 'carry': 1, 'equip': True}),
            Record({'item': 'Dragonfire shield', 'count': 1, 'carry': 1, 'equip': True}),
            Record({'item': 'Dusty key', 'count': 1, 'carry': 1}), Record({'item': 'Shark', 'count': 30, 'carry': 15}),
            Record({'item': anti, 'count': 1}), Record({'item': 'Coins', 'count': 1000, 'carry': 1000})]
    if clue_id in [3526, 3528]:
        needs.append(Record({'item': 'Climbing boots', 'id': 3105, 'count': 1, 'carry': 1, 'equip': True}))
    if not next_owned(s, ['Dragon dagger(p)', 'Dragon dagger', 'Dragon longsword']):
        needs += [Record({'item': 'Diamond', 'count': 1}), Record({'item': 'Dramen staff', 'count': 1})]
    if clue_id is not None:
        needs.append(Record({'item': 'Clue scroll' if clue_id in CLUE_DB else 'Casket', 'id': clue_id, 'count': 1, 'carry': 1}))
    return Record({'id': HARD_CLUE_FARM, 'label': 'Taverley hellhounds for hard clues', 'objective': HARD_CLUE_OBJECTIVE,
                   'script': 'AutoFighter', 'combat': True, 'food': 'Shark', 'needs': needs,
                   'travel': Tile(2861, 9841, 0) if clue_id is None else None,
                   'settings': {'target': 'Hellhound', 'spot': 'Custom coordinates', 'coordinates': Tile(2861, 9841, 0),
                                'leash_radius': 8, 'combat_style': 'melee', 'melee_style': 'strength', 'use_special': True,
                                'solve_clues': True, 'banking': 'Auto', 'food': 'Shark', 'food_withdraw': 15, 'panic_hp': 25,
                                'bury_bones': False, 'loot': ['Clue scroll'], 'avoid_herbs': [], 'loadout': '',
                                'travel_coins': 1000, 'travel_items': ['Dusty key'], 'bank_at_loot_slots': 27},
                   'abandon_clue_id': clue_id if abandon else None})


def next_owned(s, names):
    for name in names:
        if stock_of(s, name) > 0:
            return name
    return None


def hard_clue_plan(s, memory, random, clue_id=None):
    base = train(s, {'attack': 60, 'strength': 60, 'defence': 60, 'hitpoints': 60, 'prayer': 43}, memory, random)
    if base:
        return base
    lost_city = prepare_quest(s, quest_record('zanaris'), memory, random)
    if lost_city:
        return lost_city
    if clue_id is None:
        clue_id = owned_clue_id(s.stock)
    abandon = clue_id is not None and not s.wilderness and clue_requirements(clue_id)['wilderness']
    if clue_id is not None and not abandon:
        missing = missing_clue_requirements(clue_id, s)
        training = train(s, missing['skills'], memory, random)
        if training and training.script:
            return training
        abandon = bool(training)
        for name in missing['quests']:
            plan = prepare_quest(s, next_quest(name), memory, random)
            if plan and plan.script:
                return plan
            if plan:
                abandon = True
                break
    levels = {}
    if stock_of(s, 'Shark') < 30:
        levels = {'fishing': 76, 'cooking': 80}
    if not next_owned(s, ['Superantipoison(4)', 'Superantipoison(3)', 'Superantipoison(2)', 'Superantipoison(1)']):
        levels['herblore'] = 48
    if not next_owned(s, ['Dragon dagger(p)', 'Dragon dagger', 'Dragon longsword']) and stock_of(s, 'Diamond') < 1:
        levels['crafting'] = 43
    supplies = train(s, levels, memory, random)
    if supplies:
        return supplies
    if not next_owned(s, ['Dragon dagger(p)', 'Dragon dagger', 'Dragon longsword']) and stock_of(s, 'Dramen staff') < 1:
        return Record({'reason': 'Need a Dramen staff for hard clue weapon preparation'})
    for item, activity_id in [('Dusty key', 'hard-clue-dusty-key'), ('Dragonfire shield', 'hard-clue-shield')]:
        if stock_of(s, item) > 0:
            continue
        if memory.cooldowns.get(activity_id, 0) > s.now:
            return Record({'reason': 'Hard clue access is cooling down'})
        from bots.account_leveler.equipment import melee_equipment
        return Record({'id': activity_id, 'label': 'Fetch ' + item, 'objective': HARD_CLUE_OBJECTIVE,
                       'script': 'HardClueAccess', 'settings': {'item': item}, 'combat': True, 'food': 'Shark',
                       'needs': melee_equipment(s) + [Record({'item': 'Shark', 'count': 20, 'carry': 20})], 'output': {'item': item, 'count': 1}})
    if clue_id in [3526, 3528] and stock_of(s, 'Climbing boots') < 1:
        if not s.quests.get('Death Plateau'):
            quest = prepare_quest(s, quest_record('death'), memory, random)
            if quest:
                return quest
        if memory.cooldowns.get('hard-clue-boots', 0) > s.now:
            return Record({'reason': 'Climbing boots recovery is cooling down'})
        return Record({'id': 'hard-clue-boots', 'label': 'Replace Climbing boots', 'objective': HARD_CLUE_OBJECTIVE,
                       'script': 'HardClueAccess', 'settings': {'item': 'Climbing boots'}, 'needs': [Record({'item': 'Coins', 'count': 200, 'carry': 200}), Record({'item': 'Shark', 'count': 6, 'carry': 6})],
                       'food': 'Shark', 'output': {'item': 'Climbing boots', 'id': 3105, 'count': 1}})
    if memory.cooldowns.get(HARD_CLUE_FARM, 0) > s.now:
        return Record({'reason': 'Hard clue camp is cooling down'})
    return clue_activity(s, clue_id, abandon)



def banked_clue_plan(s, memory):
    from bots.account_leveler.combat import food_for
    for clue_id in list(CLUE_DB.keys()) + list(CASKET_IDS.keys()):
        if stock_of(s, '#' + str(clue_id)) < 1 or memory.cooldowns.get('clue:' + str(clue_id), 0) > s.now:
            continue
        missing = missing_clue_requirements(clue_id, s)
        if missing['skills'] or missing['quests'] or not s.wilderness and clue_requirements(clue_id)['wilderness']:
            continue
        if clue_id in [3526, 3528] and stock_of(s, 'Climbing boots') < 1:
            continue
        food = food_for(s)
        boots = [Record({'item': 'Climbing boots', 'id': 3105, 'count': 1, 'carry': 1, 'equip': True})] if clue_id in [3526, 3528] else []
        return Record({'id': 'clue:' + str(clue_id), 'label': 'Solve banked clue', 'objective': 'hard-clues',
                       'script': 'BankedClue', 'settings': {'food': food}, 'needs': [
                           Record({'item': 'Clue scroll' if clue_id in CLUE_DB else 'Casket', 'id': clue_id, 'count': 1, 'carry': 1}),
                           Record({'item': food, 'count': 12, 'carry': 12})] + boots, 'food': food})
    return None

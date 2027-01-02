"""In Search of the Myreque quest module (routequest).

Ported from the authoritative server scripts in
Server/content/scripts/quests/quest_routequest/scripts/*.rs2 and the stage/option
reference in 274bot/crates/script/paths/289/routequest.json (MIT), following the
lc-law-rc stdlib quest-module pattern.  Requirements: Nature Spirit complete,
Agility 25.  Stages run 0 -> 5 -> 10 -> 15 -> 20 -> 25 -> 52 -> 55 -> 60 -> 65
-> 70 -> 80 -> 85 -> 90 -> 95 -> 97 -> 100 -> 105 (complete).

Exports the QuestModule `routequest` and `decide`.
"""

from rs2004.catalogs.record import Record
from rs2004.game import skills
from rs2004.messages import game_messages
from rs2004.quests.data import quest_record
from rs2004.quests.defs.routequest.areas import FOODS, MEMBERS, RQ_STAGE, in_cave_region, in_hideout, in_hideout_post, in_hideout_pre, in_hollows_surface
from rs2004.quests.defs.routequest.journal import read_routequest_progress, reset_routequest_progress
from rs2004.quests.defs.routequest.steps import board_boat, climb_ladder, cross_bridge, enter_hideout_door, fight_hellhound, hound_alive, leave_hideout, make_member_step, member_cursor, reset_member_cursor, search_false_wall, squeeze_into_hideout, talk_curpile, talk_cyreg, talk_stranger, talk_vanstrom_start, talk_veliaf_deliver, talk_veliaf_exit, talk_veliaf_intro, talk_veliaf_retry
from rs2004.quests.defs.routequest.supplies import TOOLS, food_held, kit_step, provision
from rs2004.quests.engine.trace import format_tile
from rs2004.quests.engine.types import QuestModule, QuestSustain
from rs2004.tabs import quests

__all__ = ['decide', 'routequest', 'provision']


def custom(name, run):
    return Record({'kind': 'custom', 'name': name, 'run': run})


def wait(reason):
    return Record({'kind': 'wait', 'reason': reason})


def inside_one_way_area(tile):
    """One-way/scripted areas where generic resume banking must wait."""
    return in_hollows_surface(tile) or in_cave_region(tile)


def _stage_of(snap):
    progress_stage = snap.progress.stage if snap.progress is not None else None
    if progress_stage is not None:
        return progress_stage
    return snap.stage


def _talk_step(name, run):
    return custom(name, run)


def decide(snap):
    if snap.journal == 'unknown':
        return wait('quest journal not loaded')
    if snap.journal == 'complete':
        return Record({'kind': 'done'})
    stage = _stage_of(snap)
    if stage is None:
        return wait('In Search of the Myreque journal stage unavailable')
    if stage >= RQ_STAGE.COMPLETE:
        return Record({'kind': 'done'})
    tile = snap.tile
    if tile is None:
        return wait('player location unavailable')
    if stage < RQ_STAGE.INTRODUCED_VELIAF:
        reset_member_cursor()
    # Bank-first kit and sustain provisioning (owns_inventory bypasses the engine's own block).
    kit = kit_step(snap, stage, tile)
    if kit is not None:
        return kit
    flags = snap.progress.flags if snap.progress is not None else set()

    if stage == RQ_STAGE.NOT_STARTED:
        return _talk_step('talk to Vanstrom Klause in the Hair of the Dog', talk_vanstrom_start)
    if stage in [RQ_STAGE.STARTED, RQ_STAGE.SPOKE_TO_BOATMAN, RQ_STAGE.BOATMAN_AGREED]:
        return _talk_step('persuade Cyreg Paddlehorn in Mort\'ton', talk_cyreg)
    if stage == RQ_STAGE.BOATMAN_REPAIRED:
        return _talk_step('pay 10gp and take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.ENTERED_HOLLOWS:
        if in_hollows_surface(tile):
            return _talk_step('repair the rope bridge rungs and cross the Hollows', cross_bridge)
        if in_cave_region(tile):
            return wait('entered the Hollows; waiting for the journal stage to settle')
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.FOUND_GUARD:
        if in_hollows_surface(tile):
            return _talk_step("answer Curpile Fyod's questions", talk_curpile)
        if in_cave_region(tile):
            return wait('at the Hollows; waiting for the journal stage to settle')
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.ANSWERED_QUESTIONS:
        if in_hollows_surface(tile):
            return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
        if in_cave_region(tile):
            return wait('opened the hideout entrance; waiting for the journal to read stage 60')
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.ENTERED_UNDERGROUND:
        if in_hideout_pre(tile):
            return _talk_step('introduce yourself to Veliaf Hurtz', talk_veliaf_intro)
        if in_hollows_surface(tile):
            return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
        if in_cave_region(tile):
            return _talk_step('squeeze past the stalagmite into the hideout', squeeze_into_hideout)
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.INTRODUCED_VELIAF:
        if not in_hideout_pre(tile):
            if in_hollows_surface(tile):
                return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
            if in_cave_region(tile):
                if in_hideout_post(tile):
                    return wait('outside the pre-ambush hideout room; waiting for the journal to settle')
                return _talk_step('squeeze past the stalagmite into the hideout', squeeze_into_hideout)
            return _talk_step('take the swamp boat to the Hollows', board_boat)
        if 'all-introduced' in flags:
            return _talk_step('give Veliaf the six steel weapons', talk_veliaf_deliver)
        met_flags = [flag for flag in flags if flag.startswith('met-')]
        if len(met_flags) > 0:
            missing = [m for m in MEMBERS if ('met-' + m.key) not in flags]
            if len(missing) == 0:
                return _talk_step('give Veliaf the six steel weapons', talk_veliaf_deliver)
            member = missing[0]
            return _talk_step(f'introduce yourself to {member.name}', make_member_step(member, False))
        member = MEMBERS[member_cursor() % len(MEMBERS)]
        return _talk_step(f'introduce yourself to {member.name}', make_member_step(member, True))
    if stage == RQ_STAGE.ENTER_CUTSCENE:
        if in_hideout_pre(tile):
            return _talk_step('talk to Veliaf to retry the ambush cutscene', talk_veliaf_retry)
        if in_hollows_surface(tile):
            return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
        if in_cave_region(tile):
            return _talk_step('squeeze past the stalagmite into the hideout', squeeze_into_hideout)
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.AMBUSH or stage == RQ_STAGE.SAVED_MYREQUE:
        defeated = 'hellhound-defeated' in flags or not hound_alive()
        if in_hideout_post(tile):
            if stage == RQ_STAGE.SAVED_MYREQUE or defeated:
                if stage == RQ_STAGE.AMBUSH and defeated:
                    return wait('Skeleton Hellhound defeated; waiting for Veliaf to calm down')
                return _talk_step('ask Veliaf how to get out of here', talk_veliaf_exit)
            return _talk_step('kill the Skeleton Hellhound', fight_hellhound)
        if in_hideout_pre(tile):
            return wait('in the pre-ambush hideout copy during the ambush; waiting for the cutscene to finish')
        if in_hollows_surface(tile):
            return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
        if in_cave_region(tile):
            return _talk_step('squeeze past the stalagmite into the hideout', squeeze_into_hideout)
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.TOLD_EXIT_ROUTE:
        if in_hideout(tile):
            return _talk_step('leave the Myreque hideout through the cave entrance', leave_hideout)
        if in_cave_region(tile):
            return _talk_step('search the moveable wall in the inn basement', search_false_wall)
        if in_hollows_surface(tile):
            return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
        return _talk_step('take the swamp boat to the Hollows', board_boat)
    if stage == RQ_STAGE.DISCOVERED_WALL:
        if not in_cave_region(tile):
            if in_hollows_surface(tile):
                return _talk_step('open the Myreque hideout entrance at (3509,3447)', enter_hideout_door)
            return _talk_step('take the swamp boat to the Hollows', board_boat)
        if tile.z < 9830:
            return _talk_step('search the moveable wall in the inn basement', search_false_wall)
        return _talk_step('climb the inn basement ladder to Canifis', climb_ladder)
    if stage == RQ_STAGE.FOUND_EXIT or stage == RQ_STAGE.SPOKE_TO_STRANGER:
        return _talk_step('confront the stranger in Canifis', talk_stranger)
    return wait(f'In Search of the Myreque stage {stage} is not implemented')


def readiness():
    gaps = []
    if quests.status('Nature Spirit') != 'complete':
        gaps.append('Nature Spirit not complete')
    if skills.level('agility') < 25:
        gaps.append(f'agility {skills.level("agility")}/25')
    if len(gaps) > 0:
        return f"In Search of the Myreque needs {', '.join(gaps)}"
    if skills.level('hitpoints') < 30 or skills.level('attack') < 30:
        return 'In Search of the Myreque ends in a level-97 Skeleton Hellhound fight; bring food and a weapon'
    return None


def observe(snap, step):
    at = snap.tile
    doing = step.name if step.kind == 'custom' else step.kind
    said = ' / '.join([m.text for m in game_messages.recent(3)])
    hp = round(skills.hp_fraction() * 100)
    stage = snap.stage if snap.stage is not None else '?'
    return [
        f'routequest: stage={stage} {format_tile(at)} step={doing} free={snap.free_slots} food={food_held(snap)} hp={hp}%',
        ('routequest: the server has said nothing recently' if said == '' else f'routequest: last said — {said}'),
    ]


def _on_start():
    reset_routequest_progress()
    reset_member_cursor()


routequest = QuestModule(**{
    'record': quest_record('routequest'),
    'bank': 'nearest',
    'tools': list(TOOLS),
    'owns_inventory': True,
    'coin_float': 0,
    'read_progress': read_routequest_progress,
    'resume_at': inside_one_way_area,
    'sustain': QuestSustain(list(FOODS), 0.6),
    'warn_readiness': readiness,
    'on_start': _on_start,
    'observe': observe,
    'decide': decide,
})

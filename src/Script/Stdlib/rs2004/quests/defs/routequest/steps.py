"""Custom step generators for In Search of the Myreque.

Every multi-page or option-dependent interaction is driven here with explicit
logging instead of a blind option guess.  Sources: the server scripts in
Server/content/scripts/quests/quest_routequest/scripts/ (vanstorm, morton,
hollow, myreque, cutscene, journal) and 274bot's routequest.json reference.
"""

import _core
from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog, modals
from rs2004.entities import locs, npcs
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.items import inventory
from rs2004.quests.defs.legends.fight import fight
from rs2004.quests.defs.routequest.areas import MEMBERS, RQ_ID, RQ_LOC_ID, RQ_NPC_ID, RQ_TILE, in_cave_region, in_hideout, in_hollows_surface
from rs2004.quests.exec.primitives import LineRule, after_dialogue_action, pick_by_line, pick_preferred, talk_op
from rs2004.quests.exec.prompts import settle_scene
from rs2004.traversal import traversal

__all__ = [
    'drive_dialogue', 'talk_to', 'board_boat', 'cross_bridge', 'enter_hideout_door',
    'squeeze_into_hideout', 'leave_hideout', 'search_false_wall', 'climb_ladder',
    'talk_vanstrom_start', 'talk_cyreg', 'talk_curpile', 'talk_veliaf_intro',
    'make_member_step', 'member_cursor', 'reset_member_cursor', 'talk_veliaf_deliver',
    'talk_veliaf_retry', 'talk_veliaf_exit', 'talk_stranger', 'fight_hellhound',
    'hound_alive', 'walk_to',
]

# ---------------------------------------------------------------- constants

VANSTROM_NAMES = ['Vanstrom Klause', 'Stranger']
VANSTROM_IDS = [RQ_NPC_ID.VANSTROM_SITTING, RQ_NPC_ID.STRANGER]

VANSTROM_START_PREFER = [
    "Yes, I'll do it!",
    'Perhaps I could help you out here.',
    'Why do they need help? Are they in trouble?',
    'What friends are these?',
    'Ok, thanks.',
]

CYREG_PREFER = [
    'Give wooden planks to Cyreg.',
    "What kind of a man are you to say that you don't care?",
    "If you don't tell me, their deaths are on your head!",
    'Resourceful enough to get their own steel weapons?',
    "Well, I guess they'll just die without weapons.",
    'Ok, thanks.',
    'Ok thanks.',
]

CURPILE_PREFER = ["I've come to help the Myreque, I've brought weapons."]

# His dialogue picks 3 of 6 questions at random; the Rule matches the question line to its right answer.
CURPILE_RULES = [
    LineRule('youngest member', 'Ivan Strom'),
    LineRule('only female member', 'Sani Piliu'),
    LineRule('leader of the myreque', 'Veliaf Hurtz'),
    LineRule('originally a scholar', 'Polmafi Ferdygris'),
    LineRule('previously a scholar', 'Polmafi Ferdygris'),
    LineRule('was previously a scholar', 'Polmafi Ferdygris'),
    LineRule("boatman's name", 'Cyreg Paddlehorn'),
    LineRule('boatman', 'Cyreg Paddlehorn'),
    LineRule('family is rumoured', 'Drakan'),
    LineRule('family is rumored', 'Drakan'),
    LineRule('rule morytania', 'Drakan'),
]

VELIAF_MEMBER_PREFER = ['Ok, thanks.']
VELIAF_DELIVER_PREFER = ["Ok, I'll go get them.", 'Ok, thanks.']
VELIAF_EXIT_PREFER = ['How do I get out of here?', 'Ok, thanks.']
VELIAF_EXIT_ONCE = ['How do I get out of here?']

NEVER_OPENED_TICKS = 25
ENDED_TICKS = 12

_member_cursor = [0]


def reset_member_cursor():
    _member_cursor[0] = 0


def member_cursor():
    return _member_cursor[0]


# ---------------------------------------------------------------- movement & lookup

def walk_to(dest, radius, log, timeout_ms=300000):
    """Walk to within radius of dest on its level. Use with yield from."""
    here = game.tile()
    if here is not None and here.level == dest.level and here.distance_to(dest) <= radius:
        return True
    walked = yield from traversal.walk_resilient(dest, radius=radius, attempts=3, timeout_ms=timeout_ms, log=log)
    if not walked:
        log(f'could not walk to ({dest.x},{dest.z},{dest.level})')
    return walked


def _at(tile, radius=0):
    here = game.tile()
    if here is None:
        return False
    return here.level == tile.level and here.distance_to(tile) <= radius


def _dialog_up():
    return chat_dialog.is_open() or chat_dialog.can_continue()


def find_npc_near(anchor, names, ids, radius=6):
    if names:
        found = npcs.query().name(*names).within_of(anchor, radius).within(14).nearest()
        if found is not None:
            return found
    if ids:
        return npcs.query().id(*ids).within_of(anchor, radius).within(14).nearest()
    return None


def find_loc_exact(tile, ids, op, radius=14):
    query = locs.query().id(*ids).action(op).within(radius)
    for loc in query.results():
        if loc.tile().equals(tile):
            return loc
    return None


# ---------------------------------------------------------------- dialogue


def _curpile_pick(options):
    """Choose Curpile's right answer from the option set alone (the question line is not always retained)."""
    joined = ' | '.join(options).lower()
    wanted = None
    if 'ivan strom' in joined:
        wanted = 'ivan strom'
    elif 'santi peliou' in joined or 'sani peridou' in joined or 'sandi pherimou' in joined:
        wanted = 'sani piliu'
    elif 'harold evans' in joined and 'veliaf hurtz' in joined:
        wanted = 'veliaf hurtz'
    elif 'polmafi ferdygris' in joined:
        wanted = 'polmafi ferdygris'
    elif 'paddleman' in joined or 'paddlebone' in joined or 'gyrec' in joined:
        wanted = 'cyreg paddlehorn'
    elif 'drakan' in joined:
        wanted = 'drakan'
    if wanted is not None:
        for o in options:
            if wanted in o.lower():
                return o
    return None

def drive_dialogue(prefer, log, rules=None, once=None, ms=90000):
    """Click through a dialogue, choosing LineRules then prefer, closing mesboxes. Use with yield from."""
    prefs = list(prefer or [])
    once_list = list(once or [])
    deadline = _core.step_time() + ms
    quiet = 0
    spoke = False
    spoken = []
    while _core.step_time() < deadline:
        if chat_dialog.can_continue():
            spoke = True
            advanced = yield from chat_dialog.continue_()
            yield from after_dialogue_action(advanced, 1)
            quiet = 0
            continue
        opts = chat_dialog.options()
        if len(opts) > 0:
            spoke = True
            pick = None
            if rules:
                pick = pick_by_line(spoken, opts, rules)
                if pick is None:
                    pick = _curpile_pick(opts)
            if pick is None:
                pick = pick_preferred(opts, prefs)
            if pick is None:
                log(f"no preferred option in [{' | '.join(opts)}]")
                return False
            log(f'chose "{pick}" from [{" | ".join(opts)}]')
            advanced = yield from chat_dialog.choose_option(pick)
            yield from after_dialogue_action(advanced, 2)
            for phrase in list(once_list):
                if phrase.lower() in pick.lower():
                    once_list.remove(phrase)
                    for p in list(prefs):
                        if p.lower() in phrase.lower() or phrase.lower() in p.lower():
                            prefs.remove(p)
            quiet = 0
            continue
        if chat_dialog.is_open():
            texts = chat_dialog.texts()
            if len(texts) > 0:
                spoken = texts
        if modals.is_open():
            spoke = True
            closed = yield from modals.close()
            if not closed:
                yield from execution.delay_ticks(1)
            quiet = 0
            continue
        if not _dialog_up():
            quiet += 1
            if quiet >= ENDED_TICKS and spoke:
                return True
            if quiet >= NEVER_OPENED_TICKS:
                log('no dialogue ever opened')
                return False
        yield from execution.delay_ticks(1)
    log(f'dialogue did not finish within {ms}ms')
    return spoke and not _dialog_up()


def talk_to(log, names, ids, anchor, prefer, rules=None, once=None, ms=90000, radius=2):
    """Walk to anchor, find an NPC by name or id, talk and drive the dialogue."""
    if _dialog_up():
        # Finish a dialogue left open by an interrupted pass before reopening it.
        done = yield from drive_dialogue(prefer, log, rules, once, ms)
        if not done:
            log('a previous dialogue was still open and could not be driven to an end')
            return False
    walked = yield from walk_to(anchor, radius, log)
    if not walked:
        return False
    yield from settle_scene()
    npc = find_npc_near(anchor, names, ids, 6)
    if npc is None:
        found = yield from execution.delay_until(lambda: find_npc_near(anchor, names, ids, 6) is not None, 3000)
        npc = find_npc_near(anchor, names, ids, 6)
    if npc is None:
        log(f'no NPC {"/".join(names)} (ids {ids}) within 6 tiles of ({anchor.x},{anchor.z},{anchor.level})')
        return False
    if not _dialog_up():
        op = talk_op(npc.actions()) or 'Talk-to'
        if not npc.interact(op):
            log(f'{npc.name} at ({npc.tile().x},{npc.tile().z}) refused {op}')
            return False
        opened = yield from execution.delay_until(_dialog_up, 8000)
        if not opened:
            log(f'talking to {npc.name} never opened a dialogue')
            return False
    result = yield from drive_dialogue(prefer, log, rules, once, ms)
    return result


# ---------------------------------------------------------------- quest dialogues

def talk_vanstrom_start(log):
    result = yield from talk_to(
        log, VANSTROM_NAMES, VANSTROM_IDS, RQ_TILE.VANSTROM, VANSTROM_START_PREFER, ms=60000,
    )
    return result


def talk_cyreg(log):
    result = yield from talk_to(
        log, ['Cyreg Paddlehorn'], [RQ_NPC_ID.CYREG], RQ_TILE.CYREG, CYREG_PREFER, ms=120000,
    )
    return result


def talk_curpile(log):
    result = yield from talk_to(
        log, ['Curpile Fyod'], [RQ_NPC_ID.CURPILE], RQ_TILE.CURPILE, CURPILE_PREFER, rules=CURPILE_RULES, ms=90000,
    )
    return result


def talk_veliaf_intro(log):
    result = yield from talk_to(
        log, ['Veliaf Hurtz'], [RQ_NPC_ID.VELIAF], RQ_TILE.VELIAF_PRE, VELIAF_MEMBER_PREFER, ms=60000,
    )
    return result


def make_member_step(member, advance):
    def run(log):
        result = yield from talk_to(
            log, [member.name], [member.id], member.anchor, VELIAF_MEMBER_PREFER, ms=60000,
        )
        if result and advance:
            _member_cursor[0] = (_member_cursor[0] + 1) % len(MEMBERS)
        return result
    return run


def talk_veliaf_deliver(log):
    log('handing the six steel weapons to Veliaf; the ambush cutscene follows')
    result = yield from talk_to(
        log, ['Veliaf Hurtz'], [RQ_NPC_ID.VELIAF], RQ_TILE.VELIAF_PRE, VELIAF_DELIVER_PREFER, ms=180000,
    )
    return result


def talk_veliaf_retry(log):
    result = yield from talk_to(
        log, ['Veliaf Hurtz'], [RQ_NPC_ID.VELIAF], RQ_TILE.VELIAF_PRE, [], ms=180000,
    )
    return result


def talk_veliaf_exit(log):
    result = yield from talk_to(
        log, ['Veliaf Hurtz'], [RQ_NPC_ID.VELIAF], RQ_TILE.VELIAF_POST, VELIAF_EXIT_PREFER,
        once=VELIAF_EXIT_ONCE, ms=60000,
    )
    return result


def talk_stranger(log):
    result = yield from talk_to(
        log, VANSTROM_NAMES, VANSTROM_IDS, RQ_TILE.STRANGER, [], ms=90000,
    )
    return result


# ---------------------------------------------------------------- boat, bridge, hideout

def board_boat(log):
    """Pay Cyreg 10gp and take the swamp boat from Mort'ton to the Hollows."""
    here = game.tile()
    if in_hollows_surface(here) or in_cave_region(here):
        return True
    if inventory.count_by_id(RQ_ID.COINS) < 10:
        log(f'need 10 coins for the boat fare, held {inventory.count_by_id(RQ_ID.COINS)}')
        return False
    walked = yield from walk_to(RQ_TILE.BOAT, 3, log)
    if not walked:
        return False
    yield from settle_scene()
    boat = find_loc_exact(RQ_TILE.BOAT, [RQ_LOC_ID.ROWBOAT], 'Board', 14)
    if boat is None:
        log('no Swamp Boaty offering Board near (3523,3284,0)')
        return False
    if not boat.interact('Board'):
        log('Swamp Boaty refused Board')
        return False
    opened = yield from execution.delay_until(_dialog_up, 8000)
    if not opened:
        log('boarding the swamp boat did not open Cyreg\'s fare dialogue')
        return False
    ok = yield from drive_dialogue(["Yes, I'll pay ten gold."], log, ms=30000)
    if not ok:
        log('the boat fare dialogue did not complete')
        return False
    arrived = yield from execution.delay_until(lambda: in_hollows_surface(game.tile()), 15000)
    if not arrived:
        log('the boat journey did not teleport to the Hollows (need 10gp and stage >= 20)')
        return False
    yield from settle_scene()
    return True


def _cross_rung(target, log):
    """Repair and step onto one rope-bridge rung. Use with yield from."""
    here = game.tile()
    if here is not None and here.level == target.level and here.x == target.x and here.z == target.z:
        return True
    tx = target.x
    tz = target.z
    level = target.level
    loc = find_loc_exact(target, [RQ_LOC_ID.BRIDGE, RQ_LOC_ID.BROKEN_BRIDGE], 'Repair', 14)
    if loc is not None:
        planks_before = inventory.count_by_id(RQ_ID.WOODPLANK)
        if not loc.interact('Repair'):
            log(f'bridge rung at ({tx},{tz}) refused Repair')
            return False

        def on_this_rung():
            now = game.tile()
            return now is not None and now.level == level and now.x == tx and now.z == tz

        def repair_answered():
            return on_this_rung() or inventory.count_by_id(RQ_ID.WOODPLANK) < planks_before

        yield from execution.delay_until(repair_answered, 4000)
        if on_this_rung():
            return True
        if inventory.count_by_id(RQ_ID.WOODPLANK) < planks_before:
            # The script consumes the plank, delays a tick and then force-moves onto the rung.
            yield from execution.delay_ticks(3)
            if on_this_rung():
                return True
        else:
            log(f'bridge rung at ({tx},{tz}) took no plank (already repaired or refused); stepping across')
    fixed = find_loc_exact(target, [RQ_LOC_ID.BRIDGE], 'Walk-here', 14)
    if fixed is not None:
        if not fixed.interact('Walk-here'):
            log(f'fixed bridge rung at ({tx},{tz}) refused Walk-here')
            return False

        def on_rung():
            now = game.tile()
            return now is not None and now.level == level and now.x == tx and now.z == tz

        _y1 = yield from execution.delay_until(on_rung, 5000)
        if _y1:
            return True
    walked = yield from walk_to(target, 0, log, 15000)
    if not walked:
        log(f'could not get onto bridge rung at ({tx},{tz})')
    return walked


def cross_bridge(log):
    """Climb the south tree, repair the three broken rungs and climb the north tree down."""
    here = game.tile()
    if here is not None and here.level == 0 and here.z >= 3431 and here.distance_to(RQ_TILE.BRIDGE_EXIT) <= 4:
        return True
    # Rungs already repaired are crossed with Walk-here and consume nothing, so only require the hammer up front.
    if inventory.count_by_id(RQ_ID.HAMMER) < 1:
        log('rope bridge needs a Hammer')
        return False
    on_bridge = here is not None and here.level == 0 and here.x == 3502 and here.z >= 3427 and here.z <= 3430
    if not on_bridge:
        _y2 = yield from walk_to(RQ_TILE.SOUTH_TREE, 1, log)
        if not _y2:
            return False
        yield from settle_scene()
        south = find_loc_exact(RQ_TILE.SOUTH_TREE, [RQ_LOC_ID.PALM], 'Climb up', 12)
        if south is None:
            south = locs.query().id(RQ_LOC_ID.PALM).action('Climb up').within(10).nearest()
        if south is None:
            log('no south tree offering Climb up near (3502,3426,0)')
            return False
        if not south.interact('Climb up'):
            log('south tree refused Climb up')
            return False

        def on_start():
            now = game.tile()
            return now is not None and now.level == 0 and now.x == 3502 and now.z >= 3427 and now.z <= 3428

        _y3 = yield from execution.delay_until(on_start, 6000)
        if not _y3:
            log('climbing the south tree did not land on the bridge')
            return False
    for rung in [RQ_TILE.BRIDGE_RUNG_1, RQ_TILE.BRIDGE_RUNG_2, RQ_TILE.BRIDGE_RUNG_3]:
        now = game.tile()
        if now is not None and now.level == rung.level and now.x == rung.x and now.z >= rung.z:
            continue
        _y4 = yield from _cross_rung(rung, log)
        if not _y4:
            return False

    north = find_loc_exact(RQ_TILE.NORTH_TREE, [RQ_LOC_ID.PALM], 'Climb down', 12)
    if north is None:
        north = locs.query().id(RQ_LOC_ID.PALM).action('Climb down').within(10).nearest()
    if north is None:
        log('no north tree offering Climb down near (3502,3431,0)')
        return False
    if not north.interact('Climb down'):
        log('north tree refused Climb down')
        return False

    def past_bridge():
        now = game.tile()
        return now is not None and now.level == 0 and now.x >= 3502 and now.z >= 3431

    _y5 = yield from execution.delay_until(past_bridge, 6000)
    if not _y5:
        log('climbing the north tree did not leave the bridge')
        return False
    yield from settle_scene()
    return True


def enter_hideout_door(log):
    """Open freedomfighterentrancer at the Hollows and teleport to the cave entry."""
    here = game.tile()
    if here is not None and in_cave_region(here):
        return True
    _y6 = yield from walk_to(RQ_TILE.HIDEOUT_DOOR, 4, log)
    if not _y6:
        return False
    yield from settle_scene()
    door = find_loc_exact(RQ_TILE.HIDEOUT_DOOR, [RQ_LOC_ID.HIDEOUT_ENTRANCE], 'Open', 12)
    if door is None:
        log('no Wooden doors offering Open at (3509,3447,0)')
        return False

    def inside():
        now = game.tile()
        return now is not None and in_cave_region(now)

    if not door.interact('Open'):
        log('the Myreque hideout entrance refused Open')
        return False
    _y7 = yield from execution.delay_until(inside, 12000)
    if not _y7:
        log('opening the hideout entrance did not teleport into the underground cave')
        return False
    yield from settle_scene()
    return True


def squeeze_into_hideout(log):
    """Squeeze past route_stalagmite_cave_entrace into the hideout copy for the current stage."""
    here = game.tile()
    if in_hideout(here):
        return True
    _y8 = yield from walk_to(RQ_TILE.STALAGMITE, 2, log)
    if not _y8:
        return False
    yield from settle_scene()
    loc = find_loc_exact(RQ_TILE.STALAGMITE, [RQ_LOC_ID.STALAGMITE], 'Squeeze-past', 12)
    if loc is None:
        log('no Stalagmite offering Squeeze-past near (3492,9824,0)')
        return False
    if not loc.interact('Squeeze-past'):
        log('the stalagmite refused Squeeze-past (Agility 25 is required)')
        return False
    landed = yield from execution.delay_until(lambda: in_hideout(game.tile()), 12000)
    if not landed:
        log('Squeeze-past did not teleport into the Myreque hideout')
        return False
    yield from settle_scene()
    return True


def leave_hideout(log):
    """Use route_cavewalltunnel Enter to return to the cave landing at (3491,9824,0)."""
    here = game.tile()
    if here is None:
        return False
    if not in_hideout(here):
        return True
    target = Tile(RQ_TILE.HIDEOUT_EXIT.x, RQ_TILE.HIDEOUT_EXIT.z, here.level)
    _y9 = yield from walk_to(target, 2, log)
    if not _y9:
        return False
    yield from settle_scene()
    loc = find_loc_exact(target, [RQ_LOC_ID.CAVE_TUNNEL], 'Enter', 12)
    if loc is None:
        log(f'no Cave entrance offering Enter near ({target.x},{target.z},{target.level})')
        return False

    def outside():
        now = game.tile()
        return now is not None and not in_hideout(now) and now.level == 0 and now.z >= 9700

    if not loc.interact('Enter'):
        log('the hideout cave entrance refused Enter')
        return False
    _y10 = yield from execution.delay_until(outside, 12000)
    if not _y10:
        log('leaving the hideout did not teleport to the cave landing')
        return False
    yield from settle_scene()
    return True


def search_false_wall(log):
    """Search thrttavernbasementfalsewall and let the script place us through it."""
    _y11 = yield from walk_to(RQ_TILE.FALSE_WALL, 2, log)
    if not _y11:
        return False
    yield from settle_scene()
    loc = find_loc_exact(RQ_TILE.FALSE_WALL, [RQ_LOC_ID.FALSE_WALL], 'Search', 12)
    if loc is None:
        log('no Wall offering Search at (3480,9837,0)')
        return False
    here = game.tile()
    before_x = here.x if here is not None else -1
    before_z = here.z if here is not None else -1
    if not loc.interact('Search'):
        log('the basement wall refused Search')
        return False

    def crossed():
        now = game.tile()
        if now is not None and (now.x != before_x or now.z != before_z):
            return True
        current = locs.at(RQ_TILE.FALSE_WALL)
        return current is None or current.id != RQ_LOC_ID.FALSE_WALL

    ok = yield from execution.delay_until(crossed, 5000)
    yield from execution.delay_ticks(2)
    if not ok:
        log('searching the false wall produced no movement or wall change (stage below 90?)')
    return ok


def climb_ladder(log):
    """Use thrttavernbasementladder Climb-up to emerge south of the Hair of the Dog."""
    _y12 = yield from walk_to(RQ_TILE.BASEMENT_LADDER, 2, log)
    if not _y12:
        return False
    yield from settle_scene()
    loc = find_loc_exact(RQ_TILE.BASEMENT_LADDER, [RQ_LOC_ID.LADDER], 'Climb-up', 12)
    if loc is None:
        log('no Ladder offering Climb-up at (3477,9846,0)')
        return False
    if not loc.interact('Climb-up'):
        log('the inn basement ladder refused Climb-up')
        return False

    def surface():
        now = game.tile()
        return now is not None and now.level == 0 and now.z < 5000 and now.x < 3600

    _y13 = yield from execution.delay_until(surface, 12000)
    if not _y13:
        log('climbing the inn ladder did not reach the surface')
        return False
    yield from settle_scene()
    return True


# ---------------------------------------------------------------- hell hound

def hound_alive():
    return len([n for n in npcs.all() if n.id == RQ_NPC_ID.HELLHOUND]) > 0


def fight_hellhound(log):
    """Fight the level-97 Skeleton Hellhound summoned by the cutscene."""
    if not hound_alive():
        spawned = yield from execution.delay_until(hound_alive, 8000)
        if not spawned:
            log('no Skeleton Hellhound is present in the hideout')
            return False

    def done():
        return not hound_alive()

    log('fighting the Skeleton Hellhound')
    result = yield from fight(Record({'npc': 'Skeleton Hellhound', 'done': done, 'ms': 420000}), log)
    if not result:
        log('the Skeleton Hellhound fight did not finish within the budget')
        return False
    yield from execution.delay_ticks(2)
    return True

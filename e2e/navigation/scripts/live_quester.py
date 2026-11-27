"""Navigation-only replacement for the shared harness's quest entry script."""

import json
import _core
from rs2004 import execution
from rs2004.dialogue import chat_dialog
from rs2004.entities import locs
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.messages import game_messages
from rs2004.tabs import quests
from rs2004.traversal import traversal
from seed_helpers import send

started = False


def teleport(tile):
    yield from send('tele ' + str(tile.level) + ',' + str(tile.x // 64) + ',' + str(tile.z // 64)
                    + ',' + str(tile.x % 64) + ',' + str(tile.z % 64))
    arrived = yield from execution.delay_until(lambda: game.tile() == tile, 6000)
    assert arrived, 'preparation teleport not acknowledged'


def walk(tile):
    reached = yield from traversal.walk_to(tile, radius=0, timeout_ms=90000,
        use_teleport_catalog=False, bank_item_counts={}, log=log)
    assert reached and game.tile() == tile, 'exact navigation arrival missing: ' + str(tile)


def guild():
    outside = Tile(3191, 3363)
    inside = Tile(3191, 3362)
    yield from teleport(outside)
    yield from send('setvar qp 31')
    assert quests.points() == 31, 'guild test requires 31 points initially'
    reached = yield from traversal.walk_to(inside, radius=0, timeout_ms=15000,
        use_teleport_catalog=False, bank_item_counts={}, log=log)
    assert not reached and game.tile() == outside, 'planner admitted a 31-point account'
    mark = game_messages.mark()
    door = locs.query().id(1805).nearest()
    assert door is not None and door.interact('Open'), 'guild door unavailable'
    refused = yield from execution.delay_until(lambda: game_messages.saw_since(mark, 'at least 32 Quest Points'), 6000)
    assert refused and game.tile() == outside, 'server gate refusal missing'
    for step in range(8):
        if not chat_dialog.is_open():
            break
        if chat_dialog.can_continue():
            yield from chat_dialog.continue_()
        else:
            yield from execution.delay_ticks(1)
    assert not chat_dialog.is_open(), 'refusal dialogue did not settle'
    yield from send('setvar qp 32')
    assert quests.points() == 32, '32-point update missing'
    yield from walk(inside)
    assert not chat_dialog.is_open(), 'entrance greeting still open'
    yield from walk(Tile(3188, 3354, 1))
    yield from walk(Tile(3188, 3358))
    yield from walk(outside)
    log('NAV_GUILD_PASS ' + json.dumps({'points': quests.points(), 'tile': str(game.tile())}))


def agility():
    failures = []
    messages = []
    def note(message):
        log(message)
        messages.append(message)
        if 'Agility roll failed' in message:
            failures.append(message)
    for trial in range(64):
        messages.clear()
        yield from teleport(Tile(2649, 9562))
        mark = game_messages.mark()
        reached = yield from traversal.walk_to(Tile(2647, 9557), radius=0, timeout_ms=90000,
            use_teleport_catalog=False, bank_item_counts={}, log=note)
        assert reached and game.tile() == Tile(2647, 9557), 'agility crossing did not arrive'
        finished = yield from execution.delay_until(lambda: game_messages.saw_since(mark, 'safely cross'), 6000)
        assert finished, 'server crossing script did not finish'
        if failures:
            assert not any(['repath' in message.lower() for message in messages]), 'failure recovery repathed instead of retrying'
            log('NAV_AGILITY_PASS ' + json.dumps({'crossings': trial + 1, 'failures': failures,
                                                'tile': str(game.tile())}))
            return
    assert False, 'no real agility failure observed in 64 crossings'


def loop():
    global started
    if started:
        return 600
    started = True
    config = settings.get('AIOQuester', {})
    case = config.get('e2e_case')
    passed = False
    detail = ''
    try:
        if config.get('e2e_infinite_run', True):
            yield from send('infiniterun')
        before = _core.step_time()
        yield from execution.delay_ticks(10)
        elapsed = _core.step_time() - before
        log('NAV_TICK_SAMPLE ' + str(elapsed))
        assert 5000 <= elapsed <= 8000, 'requires nominal 600 ms server ticks'
        if case == 'gd':
            yield from guild()
        else:
            assert case == 'ag', 'unknown navigation case'
            yield from agility()
        passed = True
    except Exception as error:
        detail = str(error)
    log('E2E_RESULT ' + json.dumps({'case': case, 'name': game.my_name(), 'passed': passed, 'detail': detail}))
    stop_account()
    return 600

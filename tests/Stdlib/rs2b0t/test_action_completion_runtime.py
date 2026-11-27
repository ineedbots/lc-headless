"""Acknowledged action timing from rs2b0t #935 (MIT, see thirdparty/rs2b0t)."""

import _core
import rs2004.random_events as randoms
import rs2004.trade as trading
from rs2004 import execution
from rs2004.bank import bank, wait_bank_ready
from rs2004.bot import AbstractBot
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.quests.exec.primitives import after_dialogue_action, drive_dialog, open_dialogue
from rs2004.reach import find_scene_target, reach
from rs2004.upkeep import recover, stall_reason

REAL_TICK_WAIT = execution.delay_until_ticks


def scene_target(arrival):
    world = Scene()
    target = Fake(id=7)
    reads = [0]

    def read():
        reads[0] += 1
        return target if world.ticks >= arrival else None

    found = run_wait(find_scene_target(read, 2))
    expect(found).to_be(target if arrival <= 2 else None)
    expect(world.ticks).to_be(min(arrival, 2))
    expect(reads[0]).to_be(min(arrival, 2) + 1)


test_each([0, 1, 2, 3])('scene targets appear at tick %s or exhaust the retry budget', scene_target)


def dialogue_fallback(advanced, page):
    world = Scene()
    world.chat.pages = page
    run_wait(after_dialogue_action(advanced, 2))
    expect(world.ticks).to_be(0 if advanced and page else 2)


test_each([[True, ['continue']], [True, [['Yes']]], [True, []], [False, ['continue']]])(
    'dialogue acknowledgement %s with page %s selects bounded fallback', dialogue_fallback)


def dialogue_chain():
    world = Scene()
    world.chat.pages = ['continue', ['Yes'], 'continue']
    expect(run_wait(drive_dialog(['Yes'], world.log))).to_be(True)
    expect(world.ticks).to_be(1)


test('a dialogue drives acknowledged pages without sleeping between them', dialogue_chain)


def npc_appears():
    world = Scene()
    def reached(find, op, expect, open_when_unreachable=False, expect_ms=0, what='', log=None):
        expect_name = find().name
        assert expect_name == 'Guide' and op == 'Talk-to'
        return 'done'
        yield

    spy_on(reach, 'entity_op', impl=reached)
    world.later(lambda: world.npc('Guide', ['Talk-to']))
    expect(run_wait(open_dialogue('Guide', world.log))).to_be(True)
    expect(world.ticks).to_be(1)


test('opening dialogue waits for a delayed scene NPC', npc_appears)


def ready_bank(mode):
    world = Scene()
    opened = [mode != 'closed']
    ready = [mode == 'empty']
    spy_on(bank, 'is_open', impl=lambda: opened[0])
    spy_on(bank, 'ready', impl=lambda: opened[0] and ready[0])
    spy_on(bank, 'items', returns=[])
    if mode == 'delayed':
        def arrives():
            ready[0] = True
        world.later(arrives)
    expect(run_wait(wait_bank_ready())).to_be(mode in ['empty', 'delayed'])
    expect(world.ticks).to_be(0)


test_each(['empty', 'delayed', 'unread', 'closed'])('bank readiness distinguishes %s state without pacing', ready_bank)


def restock(mode):
    world = Scene()
    state = [5 if mode in ['blocked', 'available'] else 0, True]
    buys = []

    def buy(name, quantity):
        buys.append(quantity)
        return state[0] if mode not in ['refused', 'blocked'] else 0
        yield

    spy_on(trading.shop, 'buy', impl=buy)
    spy_on(trading.shop, 'is_open', impl=lambda: state[1])
    spy_on(trading.shop, 'stock', impl=lambda: [Fake(name='Logs', count=state[0])])
    if mode in ['restocked', 'refused']:
        def arrives():
            state[0] = 5
        world.later(arrives)
    elif mode == 'closed':
        def closes():
            state[1] = False
        world.later(closes)
    expect(run_wait(trading.buy_with_restock_wait('Logs', 5, 3))).to_be(5 if mode in ['restocked', 'available'] else 0)
    expect(buys).to_equal([5, 5] if mode in ['restocked', 'refused'] else [5])


test_each(['restocked', 'empty', 'closed', 'refused', 'blocked', 'available'])('restock waiting handles %s without polling buys', restock)


def hazard(kind, mode):
    world = Scene(Tile(3000, 3000))
    spy_on(randoms, 'local_tile', impl=lambda: world.at)
    spy_on(_core, 'is_reachable', returns=False)
    spy_on(_core, 'tick', impl=lambda: world.ticks)
    spy_on(execution, 'delay_until_ticks', impl=REAL_TICK_WAIT)
    spy_on(game, 'ingame', returns=mode != 'unread')
    if kind == 'whirlpool':
        world.npc('Whirlpool', id=403)
    else:
        world.loc('Hazard', id=2141 if kind == 'poisonous gas' else 2119)

    def expire():
        world.locs = []
        world.npcs = []
        if mode == 'replaced':
            world.loc('Another hazard', id=2141 if kind == 'smoking rock' else 2119)
            world.npc('Ordinary NPC', id=1)

    if mode != 'persistent':
        world.later(lambda: None)
        world.later(expire)
    task = randoms._RandomEvents()._hazard(kind, world.at, world.log)
    finished = False
    for step in range(61):
        try:
            wait = next(task)
        except StopIteration as stopped:
            expect(stopped.value).to_be(True)
            finished = True
            break
        expect(isinstance(wait, execution.Ticks)).to_be(True)
        world.ticks += wait.count
        world.clock += 600 * wait.count
        world._pump()
    expect(finished).to_be(True)
    expect(world.ticks).to_be(2 if mode in ['expires', 'replaced'] else 60)


for kind in ['whirlpool', 'smoking rock', 'poisonous gas']:
    test_each([[kind, mode] for mode in ['expires', 'persistent', 'unread', 'replaced']])(
        '%s recovery handles %s at its original location', hazard)


def recovery_details():
    world = Scene()
    spy_on(_core, 'get_x', returns=12)
    spy_on(_core, 'get_z', returns=34)
    spy_on(_core, 'get_level', returns=1)
    bot = AbstractBot()
    spy_on(bot, 'stall_details', returns='camp cows, target missing')
    reason = stall_reason(bot, 3)
    expect('3 min at (12, 34, 1), camp cows, target missing' in reason).to_be(True)
    expect(run_wait(recover(bot, 3, world.log, reason))).to_be('restart')
    expect(world.lines[0]).to_be(reason)


test('stall recovery includes bot context without changing its outcome', recovery_details)

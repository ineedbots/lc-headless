"""Native adaptations of rs2b0t #1463 and #1465 (MIT, see thirdparty/rs2b0t)."""

import _core
from rs2004 import execution
from bots import bone_burier as bones
from bots import gem_cutter as gems
from rs2004.bank import bank, banking
from rs2004.execution import event_signal
from rs2004.settings import SettingsBag


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def bone_bank(mode):
    scene = Scene(Tile(3093, 3243))
    bot = bones.BoneBurier()
    bot.settings = SettingsBag({'fast_bank': mode != 'disabled'})
    spy_on(bot, 'log', impl=scene.log)
    spy_on(bot, 'request_finish')
    bot.on_start()
    state = {'open': False, 'withdrawals': 0, 'opens': 0}
    events = []
    row = Fake(id=526, name='Bones', count=3, actions=lambda: ['Withdraw All'])

    def open_bank(*args, **kwargs):
        state['opens'] += 1
        state['open'] = True
        events.append('open')
        return True
        yield

    def select(on):
        events.append('mode')
        return mode != 'mode-refused'
        yield

    def withdraw(id, op):
        state['withdrawals'] += 1
        events.append(('withdraw', id, op))
        if mode != 'miss' or state['withdrawals'] > 1:
            for n in range(3):
                scene.item(id, 'Bones', actions=['Bury'])
        return True

    def close():
        state['open'] = False
        events.append('close')
        return True

    spy_on(banking, 'bank_nearest', impl=open_bank)
    spy_on(bank, 'is_open', impl=lambda: state['open'])
    spy_on(bank, 'loaded', impl=lambda: state['open'])
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'items', impl=lambda: [row] if state['open'] else [])
    spy_on(bank, 'count_by_id', returns=3)
    spy_on(bank, 'set_note_mode', impl=select)
    spy_on(bank, 'withdraw_by_id', impl=withdraw)
    spy_on(_core, 'close_interfaces', impl=close)
    run_wait(bot.restock())
    if mode == 'mode-refused':
        expect(state['withdrawals']).to_be(0)
        expect(bot.trips).to_be(0)
        return
    expect(bot.trips).to_be(1)
    expect(bot.bank_exhausted).to_be(True)
    expect(len(scene.pack)).to_be(3)
    expect(events[:3]).to_equal(['open', 'mode', ('withdraw', 526, 'Withdraw All')])
    expect(state['opens']).to_be(2 if mode == 'miss' else 1)
    expect(state['withdrawals']).to_be(2 if mode == 'miss' else 1)
    expect(events.count('close')).to_be(0 if mode == 'disabled' else 1)


test_each(['normal', 'miss', 'disabled', 'mode-refused'])(
    'BoneBurier acknowledges Item mode and recovers a %s instant withdrawal', bone_bank)


def pipelined_bury():
    scene = Scene()
    bot = bones.BoneBurier()
    bot.settings = SettingsBag({})
    spy_on(bot, 'log', impl=scene.log)
    bot.on_start()
    spy_on(bank, 'is_open', returns=False)
    spy_on(event_signal, 'pending', returns=False)
    pending = []
    clicks = []

    def bury(op):
        clicks.append(scene.clock)
        pending.append(True)
        return True

    def delay(ms):
        scene.clock += ms
        # Ignore the first two clicks, then accept only a click at a server boundary.
        if scene.clock % 600 == 0 and pending:
            scene.pack.pop()
            pending.clear()
        yield

    for n in range(3):
        scene.item(526, 'Bones', actions=['Bury'], effect=bury)
    spy_on(execution, 'delay', impl=delay)
    run_wait(bot.loop())
    expect(bot.burials).to_be(3)
    expect(len(clicks)).to_be(18)
    expect(scene.clock).to_be(1800)


test('burial rereads and retries ignored clicks at 100ms without losing confirmed counts', pipelined_bury)


def gem_bank(mode):
    scene = Scene(Tile(3200, 3200))
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire'], 'fast_bank': mode != 'disabled'})
    spy_on(bot, 'log', impl=scene.log)
    spy_on(bot, 'request_finish')
    bot.on_start()
    scene.item(1607, 'Sapphire')
    state = {'open': False, 'draws': 0, 'opens': 0}
    events = []
    rows = [Fake(id=1755, count=1, actions=lambda: ['Withdraw 1']),
            Fake(id=1623, count=100, actions=lambda: ['Withdraw All'])]

    def open_bank(*args):
        state['open'] = True
        state['opens'] += 1
        events.append('open')
        return True
        yield

    def deposit(predicate):
        events.append('deposit')
        if mode != 'deposit-miss':
            scene.pack = [item for item in scene.pack if not predicate(item.name, item.id)]
        return True
        yield

    def select(on):
        events.append('mode')
        return mode != 'mode-refused'
        yield

    def draw(id, op):
        events.append(('draw', id))
        if id == 1755:
            scene.item(id, 'Chisel')
        else:
            state['draws'] += 1
            if mode != 'miss' or state['draws'] > 1:
                for n in range(27):
                    scene.item(id, 'Uncut sapphire')
        return True

    def withdraw(id, count):
        events.append(('confirmed', id))
        draw(id, '')
        return True
        yield

    def close():
        events.append('close')
        state['open'] = False
        return True

    def close_bank(*args):
        close()
        return True
        yield

    spy_on(gems, 'nearest_bank', returns={'name': 'test', 'tile': {'x': 3200, 'z': 3200, 'level': 0}})
    spy_on(gems, 'open_bank_access', impl=open_bank)
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'ready', impl=lambda: state['open'])
    spy_on(bank, 'is_open', impl=lambda: state['open'])
    spy_on(bank, 'items', impl=lambda: rows if state['open'] else [])
    spy_on(bank, 'count_by_id', returns=100)
    spy_on(bank, 'deposit_all_matching', impl=deposit)
    spy_on(bank, 'set_note_mode', impl=select)
    spy_on(bank, 'withdraw_by_id', impl=draw)
    spy_on(bank, 'withdraw_x_by_id', impl=withdraw)
    spy_on(bank, 'close', impl=close_bank)
    spy_on(_core, 'close_interfaces', impl=close)
    run_wait(gems.BankTrip(bot).execute())
    if mode == 'deposit-miss':
        expect(events).to_equal(['open', 'deposit'])
        expect(bot.trips).to_be(0)
        return
    expect(bot.trips).to_be(1)
    expect(bot.confirmed_empty).to_equal([])
    expect(bot.empty_reads).to_equal({})
    expect(len(scene.pack)).to_be(28)
    expect(state['open']).to_be(False)
    expect(events[:2]).to_equal(['open', 'deposit'])
    expect(state['opens']).to_be(2 if mode == 'miss' else 1)
    if mode == 'normal':
        expect(events[:6]).to_equal(['open', 'deposit', 'mode', ('draw', 1755), ('draw', 1623), 'close'])
    if mode == 'miss':
        expect(('confirmed', 1623) in events).to_be(True)


test_each(['normal', 'miss', 'disabled', 'deposit-miss'])(
    'GemCutter keeps the chisel and acknowledges receipts for a %s bank pass', gem_bank)


def empty_streaks():
    scene = Scene()
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire', 'Emerald']})
    spy_on(bot, 'log', impl=scene.log)
    bot.on_start()
    sapphire, emerald = bot.targets()
    bot.note_missing(sapphire)
    bot.note_missing(sapphire)
    bot.note_missing(emerald)
    bot.note_present(sapphire)
    bot.note_missing(sapphire)
    bot.note_missing(emerald)
    expect(bot.confirmed_empty).to_equal([])
    bot.note_missing(emerald)
    expect(bot.confirmed_empty).to_equal(['emerald'])
    expect([gem.key for gem in bot.targets()]).to_equal(['sapphire'])
    bot.note_present(emerald)
    expect(bot.confirmed_empty).to_equal(['emerald'])


test('gem depletion needs three consecutive misses independently and stock resets the streak', empty_streaks)


def gem_mode_refusal():
    scene = Scene()
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire']})
    spy_on(bot, 'log', impl=scene.log)
    bot.on_start()
    spy_on(bank, 'ready', returns=True)
    spy_on(bank, 'set_note_mode', impl=answer(False))
    draw = spy_on(bank, 'withdraw_by_id', returns=True)
    close = spy_on(_core, 'close_interfaces', returns=True)
    expect(run_wait(bot.fast_bank_trip())).to_be(False)
    expect(draw.calls).to_equal([])
    expect(close.calls).to_equal([])
    expect(bot.empty_reads).to_equal({})


test('a refused Item mode sends no speculative gem withdrawals or close', gem_mode_refusal)


def wrong_receipt(kind):
    scene = Scene()
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire']})
    spy_on(bot, 'log', impl=scene.log)
    bot.on_start()
    scene.item(1755, 'Chisel')
    spy_on(bank, 'ready', returns=True)
    spy_on(bank, 'set_note_mode', impl=answer(True))
    spy_on(bank, 'items', returns=[Fake(id=1623, count=27, actions=lambda: ['Withdraw All'])])
    spy_on(_core, 'close_interfaces', returns=True)

    def withdraw(id, op):
        if kind == 'notes':
            scene.item(1624, 'Uncut sapphire', count=27)
        elif kind == 'missing-chisel':
            scene.pack.clear()
            scene.item(id, 'Uncut sapphire')
        return True

    spy_on(bank, 'withdraw_by_id', impl=withdraw)
    expect(run_wait(bot.fast_bank_trip())).to_be(False)
    expect(bot.trips).to_be(0)
    expect(bot.empty_reads).to_equal({})


test_each(['notes', 'missing-chisel', 'no-arrival'])(
    'fast gem withdrawal rejects a %s receipt without counting depletion', wrong_receipt)


def cut_burst(immediate):
    scene = Scene()
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire']})
    spy_on(bot, 'log', impl=scene.log)
    bot.on_start()
    tool = scene.item(1755, 'Chisel')
    for n in range(4):
        scene.item(1623, 'Uncut sapphire')
    calls = []

    def cut(target):
        calls.append(target.id)
        if immediate:
            scene.pack.pop()
        return True

    spy_on(tool, 'use_on', impl=cut)
    ticks = spy_on(execution, 'delay_ticks', impl=answer(None))
    run_wait(gems.Cut(bot).execute())
    expect(len(calls)).to_be(4)
    expect(len(ticks.calls)).to_be(0 if immediate else 1)


test_each([False, True])('gem burst never exceeds the held count and skips an empty-pack settle: %s', cut_burst)

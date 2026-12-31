"""Branch-specific regressions for ineedbots/mychanges through e6200afe."""

import _core
from rs2004 import execution
from rs2004.execution import event_signal
from rs2004.geometry import Tile
from rs2004.items import inventory
from rs2004.bank import bank, banking
from rs2004.settings import apply_schema
from bots import bone_burier as bones
from bots import shop_buyout as buyout
from bots import mule_trader as mule


def result(value):
    return value
    yield


def burier(scene):
    bot = bones.BoneBurier()
    bot.settings = SettingsBag({})
    spy_on(bot, 'log', impl=scene.log)
    spy_on(bot, 'request_finish')
    spy_on(bones, 'backpack_capacity', returns=28)
    spy_on(event_signal, 'pending', returns=False)
    def delay(ms):
        scene.clock += ms
        yield
    spy_on(execution, 'delay', impl=delay)
    bot.on_start()
    return bot


def bury_load():
    scene = Scene(Tile(3093, 3243))
    bot = burier(scene)
    spy_on(bank, 'is_open', returns=False)
    scene.item(2530, 'Bones', actions=['Bury'], effect=lambda op: False)
    note = scene.item(527, 'Bones', count=100)
    note.noted = True
    for n in range(5):
        scene.item(526, 'Bones', actions=['Bury'], effect=lambda op: scene.pack.pop())
    expect(bot.bone_count()).to_be(5)
    run_wait(bot.loop())
    expect(bot.burials).to_be(5)
    expect(bot.on_progress_report()['Pack']).to_be(0)
    expect([row.id for row in scene.pack]).to_equal([2530, 527])
    expect(bot.request_finish.calls).to_equal([])


test('one loop buries a load without touching tutorial bones or notes', bury_load)


def stopped_batch(mode):
    scene = Scene(Tile(3093, 3243))
    bot = burier(scene)
    calls = []
    spy_on(bank, 'is_open', returns=False)

    def bury(op):
        calls.append(op)
        if mode == 'event':
            scene.pack.pop()
            spy_on(event_signal, 'pending', returns=True)
        return mode != 'refused'

    for n in range(3):
        scene.item(526, 'Bones', actions=['Bury'], effect=bury)
    run_wait(bot.loop())
    expect(calls).to_equal(['Bury'] * (100 if mode == 'stalled' else 1))
    expect(bot.burials).to_be(1 if mode == 'event' else 0)
    expect(len(bot.request_finish.calls)).to_be(1 if mode == 'refused' else 0)


test_each(['event', 'stalled', 'refused'])('burial batch yields on events and bounds a %s load', stopped_batch)


def bank_bones():
    scene = Scene(Tile(3093, 3243))
    bot = burier(scene)
    bot.fast_bank = False
    rows = [Fake(id=2530, name='Bones', count=100, actions=lambda: ['Withdraw All']),
            Fake(id=526, name='Bones', count=3, actions=lambda: ['Withdraw All'])]
    spy_on(banking, 'bank_nearest', impl=lambda *args, **kwargs: result(True))
    spy_on(bank, 'loaded', returns=True)
    spy_on(bank, 'items', returns=rows)
    spy_on(bank, 'set_note_mode', impl=lambda on: result(True))
    spy_on(bank, 'count_by_id', impl=lambda id: 100 if id == 2530 else 3)
    clicks = []

    def withdraw(id, op='Withdraw 1'):
        clicks.append((id, op))
        for n in range(3):
            scene.item(id, 'Bones', actions=['Bury'])
        return True

    spy_on(bank, 'withdraw_by_id', impl=withdraw)
    run_wait(bot.restock())
    expect(clicks).to_equal([(526, 'Withdraw All')])
    expect(bot.trips).to_be(1)
    expect(bot.bank_exhausted).to_be(True)
    spy_on(bank, 'items', returns=rows[:1])
    bot.bank_exhausted = False
    spy_on(bank, 'is_open', returns=False)
    run_wait(bot.restock())
    expect(len(bot.request_finish.calls)).to_be(1)
    expect(len(clicks)).to_be(1)


test('bank selection and exhaustion use ordinary bone IDs while tutorial bones remain', bank_bones)


def betty_alias():
    old = buyout.LEGACY_BETTY_PRESET
    new = "Betty's runes — Port Sarim (Draynor bank)"
    for label in [old, new]:
        expect(apply_schema(SettingsBag({'shop': label}), buyout.SETTINGS)).to_equal([])
        preset = buyout.preset_by_label(label)
        expect(preset.keeper).to_be('Betty')
        expect(preset.bank_stand).to_equal(Tile(3092, 3243))
    expect(len([p for p in buyout.SHOP_PRESETS if p.keeper == 'Betty'])).to_be(1)


test('Betty banks in Draynor and the old saved label passes schema validation', betty_alias)


def noted_withdrawals():
    scene = Scene(Tile(3093, 3243))
    state = {'mode': 0, 'stock': Fake(id=1436, name='Rune essence', count=500, _ops=['Withdraw-1', 'Withdraw-5', 'Withdraw-10', 'Withdraw-All', 'Withdraw-X'])}
    modes = []
    spy_on(bank, 'is_open', returns=True)
    spy_on(bank, 'root', returns=5292)
    spy_on(bank, 'items', impl=lambda: [state['stock']])
    spy_on(_core, 'has_inventory', returns=True)
    spy_on(_core, 'get_varp', impl=lambda id: state['mode'])
    spy_on(_core, 'inv_button', returns=True)
    spy_on(_core, 'is_count_dialog_open', returns=True)
    spy_on(mule, 'live_catalog', returns=Fake(noted_of={1436: 1437}))

    def mode(text, root):
        modes.append(text)
        state['mode'] = int(text == 'Note')
        return True

    def answer(count):
        stock = state['stock']
        id = 1437 if state['mode'] == 1 else stock.id
        scene.item(id, stock.name, count=count)
        return True

    spy_on(_core, 'click_text', impl=mode)
    spy_on(_core, 'answer_count', impl=answer)
    expect(run_wait(mule.Target('Rune essence').withdraw())).to_be(True)
    expect(inventory.count_by_id(1437)).to_be(500)
    state['stock'] = Fake(id=995, name='Coins', count=1000, _ops=['Withdraw-1', 'Withdraw-5', 'Withdraw-10', 'Withdraw-All', 'Withdraw-X'])
    expect(run_wait(mule.Target('Coins').withdraw())).to_be(True)
    expect(inventory.count_by_id(995)).to_be(1000)
    expect(modes).to_equal(['Note', 'Item'])


test('MuleTrader selects actual note IDs and natural stackable IDs through the real bank facade', noted_withdrawals)


def ambiguous_mule():
    spy_on(bank, 'items', returns=[Fake(id=985, name='Half of a key', count=2), Fake(id=987, name='Half of a key', count=3)])
    withdraw = spy_on(bank, 'withdraw_x_by_id', impl=lambda *args: result(False))
    expect(run_wait(mule.Target('Half of a key').withdraw())).to_be(False)
    expect(withdraw.calls).to_equal([])
    spy_on(mule, 'live_catalog', returns=Fake(noted_of={987: 988}))
    expect(run_wait(mule.Target('Half of a key', 987, 988).withdraw())).to_be(False)
    expect(withdraw.calls).to_equal([(987, 3, 988)])


test('MuleTrader refuses ambiguous bank names and retains exact qualified IDs on failure', ambiguous_mule)

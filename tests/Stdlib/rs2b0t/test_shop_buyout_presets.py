"""rs2b0t's test/scripts/ShopBuyout/shopPresets.test.ts (MIT, see thirdparty/rs2b0t), on spec.py's describe, test and expect."""

from bots.shop_buyout import SHOP_PRESETS, preset_buyable_names, preset_by_label, shop_record_of


def _fn1():
    def _fn2():
        labels = [p.label for p in SHOP_PRESETS]
        expect(len(set(labels))).to_be(len(labels))
    test('labels are unique (they are the dropdown options)', _fn2)

    def _fn3():
        for p in SHOP_PRESETS:
            expect(shop_record_of(p.keeper), f"no shopdb shop for keeper '{p.keeper}' ({p.label})").to_be_defined()
    test('every keeper matches a shopdb shopkeeper (catches typos on new shops)', _fn3)

    def _fn4():
        expect(preset_by_label(SHOP_PRESETS[0].label).keeper).to_be(SHOP_PRESETS[0].keeper)
        expect(preset_by_label('nope')).to_be_undefined()
    test('presetByLabel round-trips; unknown label -> undefined', _fn4)

    def _fn5():
        names = [n.lower() for n in preset_buyable_names()]
        expect(len([n for n in names if 'rune' in n]) > 0).to_be(True)
        expect(len([n for n in names if 'arrow' in n]) > 0).to_be(True)
        expect(names).to_contain('feather')
        expect(names).to_contain('vial of water')
    test('buyable names cover the listed shops (arrows + feathers + runes present)', _fn5)


describe('shop presets', _fn1)


import bots.shop_buyout as buyout


def empty_stock_attempts():
    bot = Fake(rec=None, chosen=set(['feather']), session_spent=0, session_haul={}, budget_left=lambda: 100)
    task = buyout.BuyoutPass(bot)
    calls = []
    held = {'Coins': 100, 'Feather': 0}
    row = Fake(name='Feather', count=0, interact=lambda op: calls.append(op) or True)
    other = Fake(name='Bucket', count=0, interact=lambda op: calls.append('wrong item') or True)
    spy_on(shop, 'is_open', returns=True)
    spy_on(shop, 'stock', returns=[row, other])
    spy_on(inventory, 'count', impl=lambda name: held.get(name, 0))
    for tick in range(3):
        task.settle_retry()
        task.retry_empty_stock()
    expect(calls).to_equal(['Buy 1', 'Buy 1', 'Buy 1'])
    expect(bot.session_spent).to_be(0)
    held['Coins'] = 96
    held['Feather'] = 1
    task.settle_retry()
    task.settle_retry()
    expect(bot.session_spent).to_be(4)
    expect(bot.session_haul).to_equal({'feather': 1})
    held['Coins'] = 0
    task.retry_empty_stock()
    expect(len(calls)).to_be(3)
    expect(buyout.ShopBuyout.loop_cadence).to_equal({'kind': 'server_tick', 'ticks': 1})
    expect('recheck_seconds' in buyout.SETTINGS).to_be(False)


test('empty stock sends a buy each tick and accounts for a purchase once', empty_stock_attempts)

"""Standalone TickWoodcutter and rs2b0t a34b2a1c's fletching thresholds."""

import bots.tick_woodcutter as wood
from bots.gathering import woodcut_kit as kit
from bots.gathering.tick_manip import fletching_level_for_log
from bots.gathering.woodcut_cycle import WoodcutCycle
from rs2004.settings import apply_schema


def threshold(tree, name, level):
    expect(fletching_level_for_log(name)).to_be(level)
    expect(kit.carrier_name(tree, level)).to_be(name)
    expect(kit.carrier_name(tree, level - 1)).to_be('Logs')
    expect(kit.make_one(name)).to_be(8889 if name == 'Logs' else 8874)


test_each([
    ['Tree', 'Logs', 1], ['Oak', 'Oak logs', 20], ['Willow', 'Willow logs', 35],
    ['Maple tree', 'Maple logs', 50], ['Yew', 'Yew logs', 65], ['Magic tree', 'Magic logs', 80],
])('carrier choice and first product at the fletching threshold: %p', threshold)


def configuration():
    settings = SettingsBag({})
    expect(apply_schema(settings, wood.SETTINGS)).to_equal([])
    expect(settings.str('tree_name')).to_be('Willow')
    expect(settings.bool('bank')).to_be(False)
    start = Tile(2720, 3490, 0)
    custom = Tile(3185, 3436, 0)
    anchor, stand = wood.travel_plan(settings.str('location'), start, custom)
    expect(anchor).to_be(Tile(2711, 3500, 0))
    expect(stand).to_be(Tile(2725, 3491, 0))
    expect(wood.travel_plan('Use Custom Position', start, custom)[0]).to_be(custom)
    expect(wood.travel_plan('Use Start Position', start, custom)[0]).to_be(start)
    expect(fletching_level_for_log(None)).to_be(1)
    expect(fletching_level_for_log('Teak logs')).to_be(1)
    expect(fletching_level_for_log('  WILLOW logs ')).to_be(35)


test('default camp and freeform anchors', configuration)


def drop():
    dropped = []

    def item(name, slot, noted=False):
        calls = dropped
        return Fake(name=name, slot=slot, noted=noted, interact=lambda op: calls.append((slot, op)))

    items = [item('Logs', 1), item('Willow logs', 2), item('Willow logs', 3), item('Knife', 4), item('Logs', 5, True)]
    spy_on(inventory, 'items', returns=items)
    spy_on(skills, 'level', returns=34)
    keep = kit.carrier('Willow logs')
    expect(keep.slot).to_be(1)
    kit.drop_extra(keep, 1)
    expect(dropped).to_equal([(2, 'Drop')])
    kit.drop_extra(items[1], 5)
    expect(dropped[1:]).to_equal([(1, 'Drop'), (3, 'Drop')])


test('drop only spare unnoted logs and retain the selected slot', drop)


def step(c, tick, key='willow', adjacent=True, anim=-1, xp=0, gap=600, age=0):
    return c.step(tick, tick * 600, gap, age, key, adjacent, anim, xp)


def cadence():
    c = WoodcutCycle()
    expect(step(c, 0, adjacent=False)).to_be('chop')
    expect(step(c, 1, adjacent=False)).to_be(None)
    expect(step(c, 2)).to_be('batch')
    c.dispatched(2, 1200, 0)
    expect(step(c, 2)).to_be(None)
    c.observe(1248)
    expect(step(c, 3)).to_be(None)
    expect(step(c, 4)).to_be(None)
    expect(step(c, 5)).to_be('batch')
    c.dispatched(5, 3000, 0)
    step(c, 6, xp=67)
    step(c, 7)
    expect(step(c, 8)).to_be('batch')
    expect(c.gaps).to_equal([3])
    c.dispatched(8, 4800, 67)
    expect(step(c, 9, key='next')).to_be(None)
    expect(step(c, 10, key='next')).to_be(None)
    expect(step(c, 11, key='next')).to_be(None)
    expect(step(c, 12, key='next')).to_be('batch')


test('animation and XP acknowledge a batch and a target change defers the next one', cadence)


def recovery():
    c = WoodcutCycle()
    step(c, 0)
    for start in [1, 17, 33]:
        expect(step(c, start)).to_be('batch')
        c.dispatched(start, start * 600, 0)
        for tick in range(start + 1, start + 16):
            expect(step(c, tick) == 'batch').to_be(False)
    expect(c.misses).to_be(3)
    expect(c.recovery).to_be(137)
    expect(step(c, 138)).to_be(None)
    expect(step(c, 139, age=251)).to_be(None)
    expect(step(c, 140, gap=100)).to_be(None)
    expect(step(c, 141, gap=1300)).to_be(None)
    expect(step(c, 142)).to_be('batch')


test('misses fall back to normal chopping and stale or skipped frames resync', recovery)


def batch_order(banking):
    bot = wood.TickWoodcutter()
    bot.bank_mode = banking
    calls = []

    def use(item):
        calls.append(item.name)
        return True

    def chop(op, walk):
        calls.append((op, walk))
        return True

    spy_on(inventory, 'first', returns=Fake(use_on=use))
    spy_on(kit, 'drop_extra', impl=lambda item, limit: calls.append('Drop'))
    spy_on(wood._core, 'click_button', impl=lambda component: calls.append(component))
    spy_on(wood._core, 'close_interfaces', impl=lambda: calls.append('Close'))
    expect(bot.batch(Fake(interact=chop), Fake(name='Willow logs'))).to_be(True)
    expected = ['Willow logs', 8874, 'Close', ('Chop down', False)]
    expect(calls).to_equal(expected if banking else ['Drop'] + expected)


test_each([[True], [False]])('one ordered batch without a walk, drop only in power mode: %p', batch_order)



def no_xp_recovery():
    cycle = WoodcutCycle()
    for tick in range(101):
        step(cycle, tick, anim=867)
    expect(cycle.recovery).to_be(200)
    expect(step(cycle, 101, anim=867)).to_be(None)
    expect(cycle.working).to_be(True)
    step(cycle, 102, gap=1300)
    expect(cycle.resyncs).to_be(1)
    expect(kit.usable_carrier_names('Willow', 35)).to_equal(['Willow logs', 'Logs', 'Oak logs'])


test('a minute without XP recovers with normal chopping and reports resynchronization', no_xp_recovery)



def gathering_cycle():
    from bots.gathering import woodcut_session as session
    from bots.gathering.tick_manip import profile_for_setting
    from bots.gathering.bot import GatheringBot
    scene = Scene(Tile(3200, 3200, 0))
    scene.stats['fletching'] = 35
    scene.stats['woodcutting'] = 40
    calls = []
    carrier = scene.item(1519, 'Willow logs', on_use=lambda target: calls.append('log'))
    carrier._fields['slot'] = 1
    spare = scene.item(1519, 'Willow logs')
    spare._fields['interact'] = lambda op: scene.pack.remove(spare) or True
    spare._fields['slot'] = 2
    scene.item(946, 'Knife', on_use=lambda target: calls.append('knife'))
    bot = Fake(target='Willow', anchor=scene.at, leash_radius=10, log=scene.log,
               set_status=lambda value: scene.lines.append(value), status='Starting')
    cycle = session.WoodcutSession(bot)
    expect(cycle.carrier()).to_be(carrier)
    tree = scene.loc('Willow', ['Chop down'], id=1308, tile=Tile(3201, 3200, 0), effect=lambda op: calls.append('chop'))
    tree._fields['interact'] = lambda op, walk=True: calls.append('chop') or True
    spy_on(session, 'in_reach', returns=True)
    spy_on(session._core, 'click_button', impl=lambda id: calls.append(id) or True)
    spy_on(session._core, 'close_interfaces', impl=lambda: calls.append('close') or True)
    expect(cycle.batch(tree)).to_be(True)
    expect(calls).to_equal(['knife', 8874, 'close', 'chop'])
    bot.woodcut_cycle = cycle
    bot.tick_manip = profile_for_setting('wc', '3-tick knife and log')
    bot.products = lambda: [item for item in scene.pack if item.id == 1519]
    run_wait(GatheringBot.drop_products(bot))
    expect(cycle.carrier()).to_be(carrier)
    expect(spare in scene.pack).to_be(False)
    cycle.stop()
    cycle.on_tick(Fake(tick=1))
    expect(cycle.observation).to_be(None)


test('gathering batches knife, Make-1, close and chop and keeps one carrier while dropping', gathering_cycle)


def outside_reach_chopping():
    c = WoodcutCycle()
    expect(step(c, 0, adjacent=False)).to_be('chop')
    expect(step(c, 1, adjacent=False, anim=867)).to_be('batch')
    c.dispatched(1, 600, 0)
    for tick in range(2, 8):
        action = step(c, tick, adjacent=False, anim=867)
        if tick in [4, 7]:
            expect(action).to_be('batch')
            c.dispatched(tick, tick * 600, 0)
        else:
            expect(action).to_be(None)
    expect(c.gaps).to_equal([3, 3])


def outside_reach_approach():
    c = WoodcutCycle()
    actions = [step(c, tick, adjacent=False) for tick in range(20)]
    expect('batch' in actions).to_be(False)
    expect(actions.count('chop')).to_be(3)


test('active chopping outside local reach repeats batches every three ticks', outside_reach_chopping)
test('approaching outside local reach does not start fletching', outside_reach_approach)

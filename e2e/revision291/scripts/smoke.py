"""Exercise the actual 291 wire, cache and shared scripting API at normal ticks."""
import json
from rs2004 import execution
from rs2004.bank import bank
from rs2004.entities import npcs, locs
from rs2004.game import game, chat, reader, skills, direct_navigator
from rs2004.items import inventory, equipment
from rs2004.random_solvers import rub_lamp
from seed_helpers import send

started = False


def find(id):
    return npcs.query().id(id).within(12).nearest()


def loop():
    global started
    if started:
        return 600
    started = True
    yield from execution.delay_ticks(4)
    assert game.revision() == 291 and skills.index('slayer') == 18
    assert reader.npc_type(70).name == 'Turael'
    yield from send('setstat slayer 10')
    assert skills.level('slayer') == 10 and skills.xp('slayer') > 0

    yield from send('setvar varp_399 0')
    yield from send('setvar varp_400 0')
    for npc in ['npc_1668', 'npc_1666', 'npc_1667']:
        yield from send('~npc ' + npc)
    assert find(1668) is not None and find(1668).type_id == 1670
    assert find(1666) is None and find(1667) is not None
    yield from send('setvar varp_399 8')
    assert find(1668) is None
    yield from send('setvar varp_400 -2147483648')
    assert find(1666) is not None and find(1667) is None
    yield from send('setvar varp_400 0')
    assert find(1666) is None and find(1667) is not None

    yield from send('setvar varp_399 0')
    yield from send('~loc loc_5182')
    table = locs.query().id(5182).within(3).nearest()
    assert table is not None and table.type_id == 5180
    yield from send('setvar varp_399 3')
    assert locs.query().id(5182).within(3).nearest().type_id == 5181
    yield from send('setvar varp_399 99')
    assert locs.query().id(5182).within(3).nearest() is None

    yield from send('tele 0,50,50,45,45')
    destination = game.tile().translate(2, 0)
    moved = yield from direct_navigator.walk_to(destination, radius=0, timeout_ms=12000)
    assert moved, 'walking did not reach the target'
    chat.command('~bank')
    opened = yield from execution.delay_until(bank.is_open, 8000)
    assert opened
    yield from bank.wait_ready()
    assert bank.count('Coins') >= 10000
    assert bank.withdraw('Coins')
    landed = yield from execution.delay_until(lambda: inventory.count('Coins') == 1, 8000)
    assert landed
    yield from bank.deposit_inventory()
    yield from bank.close()

    yield from send('give rune_scimitar 1')
    assert inventory.first('Rune scimitar').interact('Wield')
    worn = yield from execution.delay_until(lambda: equipment.contains('Rune scimitar'), 8000)
    assert worn
    yield from send('give macro_genilamp 1')
    before = skills.xp('strength')
    used = yield from rub_lamp('strength', log)
    assert used and skills.xp('strength') > before, 'lamp interface or reward failed'
    yield from send('~npc chicken')
    chicken = npcs.query().name('Chicken').within(8).nearest()
    assert chicken is not None and chicken.interact('Attack')
    before = skills.xp('attack') + skills.xp('strength') + skills.xp('defence') + skills.xp('hitpoints')
    fought = yield from execution.delay_until(lambda: skills.xp('attack') + skills.xp('strength') + skills.xp('defence') + skills.xp('hitpoints') > before, 30000)
    assert fought, 'combat XP was not observed'
    log('E2E_RESULT ' + json.dumps({'case': 'smoke', 'name': game.my_name(), 'passed': True,
                                    'revision': game.revision(), 'tick': game.tick(), 'tile': str(game.tile()),
                                    'checks': ['npc_varp', 'npc_varbit', 'scenery_varp', 'walking', 'bank',
                                               'equipment', 'lamp_dialogue', 'combat_xp', 'slayer']}))
    stop_account()
    return 600

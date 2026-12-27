import json
from seed_helpers import send, stash
from rs2004 import execution
from rs2004.items import inventory
started = False

def loop():
    global started
    if started:
        return 600
    started = True
    yield from execution.delay_ticks(5)
    yield from stash()
    for name in ['attack', 'strength', 'defence', 'hitpoints']:
        yield from send('setstat ' + name + ' 60')
    case = settings.get('kind')
    if case == 'p':
        yield from send('give bronze_axe 1')
    elif case == 'w':
        yield from send('give bronze_dagger 1')
        item = inventory.first('Bronze dagger')
        assert item is not None and item.interact('Wield')
        yield from execution.delay_ticks(2)
    elif case == 'i':
        yield from send('give ice_gloves 1')
        item = inventory.first('Ice gloves')
        assert item is not None and item.interact('Wear')
        yield from execution.delay_ticks(2)
    else:
        assert case == 'g'
        yield from send('give bodyrune 1')
        yield from send('give bread 1')
        yield from send('give knife 1')
    yield from send('tele 0,48,50,21,44')
    log('E2E_SEEDED ' + json.dumps({'case': case, 'name': game.my_name(), 'passed': True}))
    stop_account()
    return 600

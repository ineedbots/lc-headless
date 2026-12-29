"""Prepare a fresh character without setting target quest progress."""
import json
from rs2004 import execution
from rs2004.game import game
from rs2004.tabs import quests
from seed_helpers import send, stash

started = False


def loop():
    global started
    if started:
        return 600
    started = True
    yield from execution.delay_ticks(4)
    assert game.revision() == 291
    assert quests.points() == 0
    yield from send('tele 0,50,53,5,8' if settings.get('kind') == 'cook' else 'tele 0,50,50,50,50')
    for name, level in [('attack', 50), ('strength', 50), ('defence', 50), ('hitpoints', 50)]:
        yield from send('setstat ' + name + ' ' + str(level))
    yield from send('give coins 10000')
    yield from send('give bucket_empty 1')
    yield from send('give pot_empty 1')
    yield from stash()
    log('E2E_SEEDED ' + json.dumps({'case': settings.get('kind'), 'name': game.my_name(), 'passed': True,
                                    'qp': quests.points(), 'tile': str(game.tile())}))
    stop_account()
    return 600

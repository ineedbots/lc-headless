"""Seed only fresh navigation acceptance characters through developer commands."""

import json
from rs2004 import execution
from rs2004.game import game
from seed_helpers import send

started = False


def loop():
    global started
    if started:
        return 600
    started = True
    passed = False
    detail = ''
    try:
        yield from execution.delay_ticks(5)
        for name in ['attack', 'strength', 'defence', 'hitpoints']:
            yield from send('setstat ' + name + ' 99')
        yield from send('setstat agility 12')
        yield from send('tele 0,49,52,55,35')
        passed = True
    except Exception as error:
        detail = str(error)
    log('E2E_SEEDED ' + json.dumps({'case': settings.get('kind'), 'name': game.my_name(),
                                  'passed': passed, 'detail': detail}))
    stop_account()
    return 600

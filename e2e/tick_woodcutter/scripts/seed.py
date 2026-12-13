"""Prepare fresh development characters at Seers Willows."""
import json
from seed_helpers import send, stash


def loop():
    yield from execution.delay_ticks(5)
    case = settings.get('kind')
    for command in ['tele 0,42,54,23,44', 'setstat woodcutting 99', 'setstat fletching 99',
                    '~clearinv', 'give rune_axe 1', 'give knife 1', 'give logs 3']:
        yield from send(command)
    assert inventory.count('Logs') == 3 and inventory.contains('Knife') and inventory.contains('Rune axe')
    if case == 'bk':
        yield from stash()
    log('E2E_SEEDED ' + json.dumps({'case': case, 'name': game.my_name(), 'passed': True}))
    stop_account()
    return 600

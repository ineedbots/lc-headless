"""Seed only fresh local development characters."""
import json
from seed_helpers import send, stash

started = False


def loop():
    global started
    if started:
        return 600
    started = True
    kind = settings.get('kind')
    yield from execution.delay_ticks(5)
    yield from stash()
    yield from send('~clearbank')
    yield from send('~bank')
    ready = yield from bank.wait_ready()
    assert ready and len(bank.items()) == 0, 'seed bank clear'
    yield from bank.close()
    if kind in ['mk', 'sm', 'by']:
        yield from send('give coins 1000')
        yield from stash()
        if kind == 'sm':
            for name, count in [('rune_full_helm', 3), ('rune_platebody', 2), ('rune_plateskirt', 3)]:
                yield from send('give ' + name + ' ' + str(count))
            yield from stash()
    else:
        for name in ['iron_ore', 'copper_ore', 'tin_ore', 'coal', 'mithril_ore', 'adamantite_ore', 'runite_ore']:
            yield from send('give ' + name + ' 3')
        yield from stash()
    yield from send('tele 0,42,54,37,35')
    log('E2E_SEEDED ' + json.dumps({'case': kind, 'name': game.my_name(), 'passed': True}))
    stop_account()
    return 600

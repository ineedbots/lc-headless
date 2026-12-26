"""Prepare one newly generated scratch character; no minigame rewards are granted."""
import json
from seed_helpers import send, stash

started = False


def loop():
    global started
    if started:
        return 600
    started = True
    yield from execution.delay_ticks(5)
    yield from stash()
    yield from send('~clearbank')
    for skill in ['attack', 'strength', 'defence', 'hitpoints', 'firemaking', 'woodcutting', 'fishing', 'cooking', 'crafting', 'herblore', 'magic', 'prayer']:
        yield from send('setstat ' + skill + ' 90')
    for name, value in [('prieststart', 60), ('priestperil', 61), ('druidspirit', 110), ('morttonquest', 85), ('morttonmulti', 536870912)]:
        yield from send('setvar ' + name + ' ' + str(value))
    for item in ['tinderbox 1', 'hammer 1', 'rune_axe 1', 'lobster_pot 1', 'coins 50000', 'cert_lobster 100', 'cert_magic_logs 12', 'shadekey_silver_brown 1', 'cert_3doseprayerrestore 8']:
        yield from send('give ' + item)
    yield from stash()
    for name in ['rune_scimitar', 'rune_full_helm', 'rune_chainbody', 'rune_platelegs', 'rune_kiteshield']:
        yield from send('give ' + name + ' 1')
    for i in range(5):
        items = [item for item in inventory.items() if 'Wield' in item.actions() or 'Wear' in item.actions()]
        assert items, 'seed gear missing'
        assert items[0].interact('Wield' if 'Wield' in items[0].actions() else 'Wear')
        yield from execution.delay_ticks(2)
    kind = settings.get('kind', 'sh')
    if kind in ['un', 'tu']:
        if kind == 'un':
            yield from send('setvar morttonmulti 536870976')
        else:
            yield from send('give mort_serum3 1')
        for item in ['coins 20000', 'lobster 4', 'cert_lobster 16', 'cert_magic_logs 10', 'cert_3doseprayerrestore 10']:
            yield from send('give ' + item)
        yield from send('tele 0,54,51,32,31')
    elif kind == 'pr':
        yield from send('~bank')
        ready = yield from bank.wait_ready()
        assert ready, 'prepared access key bank'
        taken = yield from bank.withdraw_x_by_id(3466, 1)
        assert taken, 'prepared access key'
        yield from bank.close()
        for item in ['coins 20000', 'tinderbox 1', 'hammer 1', 'magic_logs 1', 'cert_magic_logs 11', 'lobster 4', 'cert_lobster 96', '3doseprayerrestore 1', 'cert_3doseprayerrestore 7']:
            yield from send('give ' + item)
        yield from send('tele 0,54,51,32,31')
    else:
        yield from send('tele 0,54,54,54,24')
    log('E2E_SEEDED ' + json.dumps({'case': kind, 'name': game.my_name(), 'passed': True}))
    stop_account()
    return 600

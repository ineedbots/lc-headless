"""Prepare only fresh fighter accounts; no target NPC state is changed."""
import json
from rs2004 import execution
from rs2004.bank import bank
from rs2004.game import game
from rs2004.items import inventory, equipment
from seed_helpers import send, stash

started = False


def loop():
    global started
    if started:
        return 600
    started = True
    kind = settings.get('kind')
    yield from execution.delay_ticks(5)
    yield from send('tele 0,50,53,5,8')
    yield from stash()
    levels = [('attack', 45), ('strength', 45), ('defence', 25), ('hitpoints', 45)] if kind == 'af' else [('attack', 80), ('strength', 80), ('defence', 70), ('hitpoints', 85)]
    for skill, level in levels + [('magic', 60), ('agility', 50), ('prayer', 1)]:
        yield from send('setstat ' + skill + ' ' + str(level))
    supplies = ['cert_trout 500', 'cert_lobster 500', 'coins 100000', 'lawrune 100', 'airrune 500', 'firerune 100']
    if kind == 'fg':
        yield from send('setvar waterfall_quest 1')
        supplies += ['glarials_amulet_waterfall_quest 1', 'rope 1']
    for item in supplies:
        yield from send('give ' + item)
    yield from stash()
    gear = ['rune_scimitar', 'mithril_chainbody', 'mithril_platelegs', 'mithril_med_helm', 'mithril_sq_shield'] if kind == 'af' else ['rune_scimitar', 'rune_chainbody', 'rune_platelegs', 'rune_med_helm', 'rune_sq_shield']
    for name in gear:
        yield from send('give ' + name + ' 1')
    for item in inventory.items():
        assert item.interact('Wield' if 'Wield' in item.actions() else 'Wear'), 'seed gear refusal'
        yield from execution.delay_ticks(2)
    assert inventory.used() == 0, 'gear was not worn'
    yield from send('give trout 1' if kind == 'af' else 'give lobster 1')
    if kind == 'fg':
        yield from send('give glarials_amulet_waterfall_quest 1')
        yield from send('give rope 1')
    yield from send('tele 0,50,52,9,51' if kind == 'af' else 'tele 0,42,54,37,35')
    assert inventory.count('Trout' if kind == 'af' else 'Lobster') == 1, 'one starting food required'
    log('E2E_SEEDED ' + json.dumps({'case': kind, 'name': game.my_name(), 'passed': True, 'tile': str(game.tile())}))
    stop_account()
    return 600

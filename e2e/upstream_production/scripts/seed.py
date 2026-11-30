"""Only fresh scratch characters are prepared; no runtime world objects are changed."""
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
    for skill, level in [('smithing', 70), ('fletching', 75), ('woodcutting', 75), ('agility', 60), ('runecraft', 60), ('hitpoints', 80)]:
        yield from send('setstat ' + skill + ' ' + str(level))
    if kind in ['sc', 'sw']:
        yield from send('give cert_steel_bar 8')
        yield from send('give hammer 1')
        yield from stash()
        yield from send('give steel_warhammer 1')
        yield from send('tele 0,49,53,49,48')
    elif kind in ['fs', 'fc']:
        yield from send('give cert_unstrung_shortbow 14')
        yield from stash()
        yield from send('give bow_string 3')
        yield from send('tele 0,49,53,49,48')
    elif kind == 'gf':
        yield from send('give rune_axe 1')
        yield from send('give knife 26')
        yield from send('give macro_triffidfruit 1')
        yield from send('tele 0,38,53,1,18')
    elif kind == 'pl':
        yield from send('give lobster 20')
        yield from send('tele 3,43,149,9,21')
    else:
        yield from send('give cert_blankrune 30')
        yield from send('give law_talisman 1')
        yield from stash()
        yield from send('give steel_sword 1')
        yield from send('give iron_med_helm 1')
        item = inventory.first('Steel sword')
        assert item is not None and item.interact('Wield'), 'seed sword'
        yield from execution.delay_ticks(2)
        yield from send('tele 0,48,50,21,43')
    log('E2E_SEEDED ' + json.dumps({'case': kind, 'name': game.my_name(), 'passed': True, 'tile': str(game.tile())}))
    stop_account()
    return 600

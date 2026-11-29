"""Prepare only newly generated scratch characters."""
import json
from seed_helpers import send, stash
from rs2004.catalogs import MINING_LOCATIONS

started = False


def teleport(tile):
    yield from send('tele ' + ','.join([str(value) for value in [tile.level, tile.x // 64, tile.z // 64, tile.x % 64, tile.z % 64]]))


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
    assert ready and len(bank.items()) == 0, 'seed empty bank'
    yield from bank.close()
    if kind == 'hi':
        for skill in ['fletching', 'woodcutting', 'attack', 'strength', 'defence', 'hitpoints']:
            yield from send('setstat ' + skill + ' 65')
        for item in ['cert_yew_logs 28', 'knife 1', 'coins 1000', 'cert_lobster 30']:
            yield from send('give ' + item)
        yield from stash()
        yield from teleport(Tile(3093, 3243, 0))
    elif kind in ['cl', 'ht']:
        for skill in ['attack', 'strength', 'defence', 'hitpoints', 'prayer', 'magic', 'fishing', 'cooking', 'herblore']:
            yield from send('setstat ' + skill + ' 80')
        yield from send('setstat agility 14')
        yield from send('setvar zanaris 6')
        yield from send('setvar dragonquest 10')
        for item in ['trail_clue_hard_sextant014 1', 'coins 1000', 'cert_shark 40', '3dose2antipoison 1', 'dusty_key 1', 'antidragonbreathshield 1', 'dragon_dagger 1']:
            yield from send('give ' + item)
        yield from stash()
        if kind == 'ht':
            for var, value in [('death_equiproom', 80), ('death_map', 8), ('troll_quest', 50), ('troll_told', 1), ('trail_status', 5)]:
                yield from send('setvar ' + var + ' ' + str(value))
            for item in ['rune_chainbody 1', 'rune_platelegs 1', 'rune_full_helm 1', 'death_climbingboots 1', 'spade 1', 'trail_sextant 1', 'trail_watch 1', 'trail_chart 1', 'cert_shark 60', '3dose2antipoison 4', 'coins 19000']:
                yield from send('give ' + item)
            yield from stash()
        yield from teleport(Tile(2449, 3482, 1))
    elif kind in ['cr', 'ca', 'cb']:
        yield from send('setstat mining 10')
        if kind == 'cr':
            for item in ['coins 200', 'bronze_pickaxe 1']:
                yield from send('give ' + item)
            yield from stash()
        site = [row for row in MINING_LOCATIONS if row.name == 'Southeast Varrock Mine'][0]
        yield from teleport(Tile.from_tile(site.spot))
    else:
        for item in (['coins 1000', 'cert_iron_ore 1000'] if kind == 'mk' else ['coins 20000']):
            yield from send('give ' + item)
        yield from stash()
        yield from teleport(Tile(2725, 3491, 0))
    log('E2E_SEEDED ' + json.dumps({'case': 'cl' if kind == 'ht' else kind, 'name': game.my_name(), 'passed': True}))
    stop_account()
    return 600

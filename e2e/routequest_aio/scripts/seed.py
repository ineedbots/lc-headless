"""Seed In Search of the Myreque with Nature Spirit complete and the quest kit banked."""

import json
import _core
from rs2004 import execution
from rs2004.bank import bank
from rs2004.game import chat, game
from rs2004.tabs import quests
from rs2004.quests.data import quest_record
from rs2004.quests.journal_text import normalize_journal
from seed_helpers import send, stash

started = False
FLAGS = [('runemysteries', 'runemysteries', 6), ('priestperil', 'priestperil', 61), ('priest', 'prieststart', 5), ('druidspirit', 'druidspirit', 110)]
POINTS = {'runemysteries': 1, 'priestperil': 1, 'priest': 1, 'druidspirit': 2}
KIT = [('steel_longsword', 1295, 1), ('steel_sword', 1281, 2),
       ('steel_dagger', 1207, 1), ('steel_mace', 1424, 1),
       ('steel_warhammer', 1339, 1), ('woodplank', 960, 6),
       ('nails', 1539, 30), ('hammer', 2347, 1),
       ('druid_pouch_empty', 2957, 1), ('mortmyremushroom', 2970, 30)]


def loop():
    global started
    if started:
        return 600
    started = True
    yield from execution.delay_ticks(5)
    assert settings.get('kind') == 'rq' and settings.get('target') == 'routequest'
    assert quests.points() == 0, 'fresh character must have zero quest points'
    assert quests.status('In Search of the Myreque') == 'not_started', 'target must be unstarted'
    yield from send('tele 0,50,53,5,8')
    yield from stash()
    for name, level in [('attack', 75), ('strength', 75), ('defence', 75), ('hitpoints', 85), ('prayer', 70), ('magic', 70), ('mining', 70), ('smithing', 70), ('cooking', 70), ('crafting', 70), ('fishing', 70), ('woodcutting', 70), ('firemaking', 70), ('thieving', 70), ('agility', 70), ('ranged', 70), ('herblore', 70), ('fletching', 70)]:
        yield from send('setstat ' + name + ' ' + str(level))
    supplies = ['coins 1000000', 'cert_lobster 1000', 'cert_3doseprayerrestore 100',
                'rune_chainbody 1', 'rune_platelegs 1', 'rune_longsword 1',
                'bronze_pickaxe 1', 'bronze_axe 1', 'knife 1', 'tinderbox 1',
                'hammer 1', 'shears 1', 'spade 1', 'bucket_empty 1', 'pot_empty 1',
                'mindrune 2000', 'airrune 4000', 'firerune 6000']
    for item in supplies:
        yield from send('give ' + item)
    yield from stash()
    for symbol, item_id, count in KIT:
        if symbol == 'mortmyremushroom':
            # The fungi are non-stackable in the pack; bank them in small batches.
            for _round in range((count + 9) // 10):
                yield from send('give ' + symbol + ' 10')
                yield from stash()
        else:
            yield from send('give ' + symbol + ' ' + str(count))
    yield from stash()
    chat.command('~bank')
    ok = yield from execution.delay_until(bank.is_open, 8000)
    assert ok, 'verification bank absent'
    ok = yield from bank.wait_ready()
    assert ok, 'verification bank contents absent'
    for name, count in [('Coins', 1000000), ('Lobster', 1000), ('Prayer potion(3)', 100), ('Rune chainbody', 1), ('Rune platelegs', 1), ('Rune longsword', 1), ('Hammer', 1)]:
        assert bank.count(name) >= count, 'missing seeded supply: ' + name
    for symbol, item_id, count in KIT:
        got = bank.count_by_id(item_id)
        assert got >= count, 'missing seeded quest kit: ' + symbol + ' (' + str(got) + '/' + str(count) + ')'
    yield from bank.close()
    for id_, variable, value in FLAGS:
        assert id_ != 'routequest', 'must never seed the target quest'
        yield from send('setvar ' + variable + ' ' + str(value))
    yield from send('setvar qp ' + str(sum([POINTS[row[0]] for row in FLAGS])))
    assert quests.points() == sum([POINTS[row[0]] for row in FLAGS]), 'prerequisite quest points mismatch'
    for id_, variable, value in FLAGS:
        _core.close_interfaces()
        closed = yield from execution.delay_until(lambda: _core.get_main_modal() == -1, 8000)
        assert closed, 'previous interface did not close'
        yield from execution.delay_ticks(2)
        lines = yield from quests.journal(quest_record(id_).name)
        log('SEED prerequisite journal', id_, lines)
        assert 'quest complete!' in normalize_journal(lines), 'prerequisite journal not complete: ' + id_
        _core.close_interfaces()
        yield from execution.delay_ticks(2)
    assert quests.status('In Search of the Myreque') == 'not_started', 'target changed during setup'
    log('E2E_SEEDED ' + json.dumps({'case': 'rq', 'name': game.my_name(), 'passed': True, 'quests': ['routequest'], 'seeded_prerequisites': [row[0] for row in FLAGS], 'expected_initial_qp': sum([POINTS[row[0]] for row in FLAGS]), 'qp': quests.points(), 'tile': str(game.tile())}))
    stop_account()
    return 600

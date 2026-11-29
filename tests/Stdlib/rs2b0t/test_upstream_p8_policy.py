"""P8 dose, capacity, key ownership and catacomb access policy (rs2b0t, MIT)."""

from bots.shades_of_mortton.bot import BOT, ShadesOfMortton
from bots.shades_of_mortton.policy import oil_doses, combine_pair, should_start_wall
from bots.shades_of_mortton.advanced_policy import expedition_tier, hunt_batch, burn_batch
from bots.shades_of_mortton.loot_policy import loot_baseline
from rs2004.mortton.data import reserve_key, spendable_keys, spendable_silver_keys, key_tier
from rs2004.mortton.route import catacomb_path, CATACOMB_DOORS
from rs2004.catalogs.record import Record


def doses():
    assert oil_doses({3430: 2, 3432: 3, 3434: 4, 3436: 5}) == 30
    assert oil_doses({3422: 1, 3428: 2}, [3422, 3424, 3426, 3428]) == 6
    assert combine_pair([Record({'id': 3430, 'slot': 0})]) is None
    assert combine_pair([Record({'id': 3436, 'slot': 2}), Record({'id': 3434, 'slot': 5})]) == [2, 5]
    assert not should_start_wall('a', 'a', True, False, 9)
    assert should_start_wall('a', 'a', False, False, 3)
    assert not should_start_wall('a', 'b', False, True, 9)


def keys():
    assert reserve_key({}) is None
    assert reserve_key({3450: 5, 3467: 2, 3469: 1}) == 3467
    spare = spendable_keys({3450: 5, 3467: 2, 3469: 1})
    assert [(key.id, key.count) for key in spare] == [(3450, 5), (3467, 1), (3469, 1)]
    assert not spendable_silver_keys({3465: 1})
    assert expedition_tier({}) == 0
    assert expedition_tier({3450: 1}) == 1
    assert expedition_tier({3469: 1}) == 4
    assert key_tier(995) == -1


def routes():
    assert catacomb_path(15, 0, {}) is None
    assert len(catacomb_path(15, 0, {3465: 1})) == 2
    assert len(catacomb_path(0, 15, {})) == 2
    assert catacomb_path(15, 15, {}) == []
    assert catacomb_path(15, 99, {3465: 1}) is None
    assert len(CATACOMB_DOORS) == 25


def capacity():
    assert hunt_batch(28, 0, 10, 10, 1, False) == 0
    assert hunt_batch(28, 0, 10, 10, 1, True) == 5
    assert hunt_batch(28, 3, 5, 20, 4, False) == 2
    assert burn_batch(8, 1, 9, 4) == 3
    assert burn_batch(8, 1, 9, 1) == 1
    baseline = loot_baseline({1123: 1}, {1123: 3, 3678: 2, 995: 20}, set())
    assert baseline.get(1123) == 1 and baseline.get(3678) == 1 and baseline.get(995) == 20
    assert loot_baseline({}, {1123: 2}, {1123}).get(1123) == 2


def manifest():
    assert BOT.name == 'ShadesOfMortton'
    assert BOT.settings_schema['prayer_potions'].default is True
    assert BOT.settings_schema['high_alchemy'].default is False
    bot = ShadesOfMortton()
    assert bot.on_progress_report()['Cremations'] == 0
    assert 'Fiyr Shade' in bot.grind_targets()


test('oil doses, partial combination and interrupted wall work', doses)
test('retain one highest-tier key while spending surplus', keys)
test('catacomb paths enforce entrance keys and allow retreat', routes)
test('preserve capacity, food and owned loot', capacity)
test('new bot manifest and headless progress', manifest)

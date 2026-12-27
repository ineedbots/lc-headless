"""P8 interrupted temple work, potion receipts and optional loot spending."""

import _core
from rs2004.catalogs.record import Record
from rs2004.execution import event_signal
from bots.shades_of_mortton.supply import Supplies
from bots.shades_of_mortton.combat import CombatSupport
from bots.shades_of_mortton.loot import LootProcessor
from bots.shades_of_mortton.temple import Temple
import bots.shades_of_mortton.temple as temple_module


def done(value=True):
    return value
    yield


def world():
    s = Scene(Tile(3506, 3315, 0))
    spy_on(event_signal, 'pending').mock_return_value(False)
    return s


def prayer_dose():
    s = world()
    points = [5]
    def drink(op):
        s.take(143)
        s.item(229, 'Vial')
        points[0] = 30
        return True
    s.item(143, 'Prayer potion(1)', effect=drink)
    spy_on(prayer, 'points').mock_implementation(lambda: points[0])
    combat = CombatSupport(Supplies(s.log), lambda: True)
    outcome = yield from combat._restore()
    assert outcome and s.has(229) and not s.has(143) and combat._dose is None
    s.item(143, 'Prayer potion(1)')
    outcome = yield from combat._restore()
    assert not outcome and combat._dose is None


def alchemy():
    s = world()
    s.item(1303, 'Rune longsword')
    s.item(561, 'Nature rune')
    s.item(554, 'Fire rune', 5)
    spy_on(game, 'open_side_tab').mock_implementation(lambda tab: done())
    def cast(spell, item):
        assert spell == 'High Level Alchemy' and item.id == 1303
        s.take(1303)
        s.take(561)
        s.take(554)
        s.item(995, 'Coins', 19200)
        return True
    spy_on(game, 'cast_on_item').mock_implementation(cast)
    sales = []
    spy_on(Supplies, 'sell_loot').mock_implementation(lambda baseline: done(sales.append(baseline) or True))
    loot = LootProcessor(Supplies(s.log))
    outcome = yield from loot.process({}, True)
    assert outcome and not s.has(1303) and inventory.count_by_id(995) == 19200
    assert len(sales) == 1 and loot._cast is None


def protect_owned_loot():
    s = world()
    s.item(1303, 'Rune longsword', 1)
    s.item(561, 'Nature rune', 10)
    s.item(554, 'Fire rune', 50)
    casts = spy_on(game, 'cast_on_item').mock_return_value(True)
    spy_on(Supplies, 'sell_loot').mock_implementation(lambda baseline: done())
    loot = LootProcessor(Supplies(s.log))
    outcome = yield from loot.process({1303: 1}, True)
    assert outcome and not casts.called()
    outcome = yield from loot.process({}, False)
    assert outcome and not casts.called()


def interrupted_repair():
    s = world()
    sanctity = [0]
    interrupted = [False]
    spy_on(event_signal, 'pending').mock_implementation(lambda: interrupted[0])
    spy_on(temple_module, 'temple_resources').mock_return_value(20)
    spy_on(temple_module, 'temple_sanctity').mock_implementation(lambda: sanctity[0])
    spy_on(temple_module, 'temple_repaired').mock_return_value(100)
    def repair(op):
        assert op == 'Repair'
        sanctity[0] = 30
        interrupted[0] = True
        return True
    s.loc('Broken Wall', ['Repair'], id=4068, effect=repair)
    temple = Temple(Supplies(s.log), lambda: done())
    outcome = yield from temple._build(25)
    assert not outcome and sanctity[0] == 30
    interrupted[0] = False
    outcome = yield from temple._build(25)
    assert outcome
    spy_on(temple_module, 'temple_repaired').mock_return_value(0)
    spy_on(temple_module, 'temple_resources').mock_return_value(0)
    outcome = yield from temple._build(25)
    assert not outcome


def missing_shop_money():
    s = world()
    spy_on(Temple, '_wake').mock_implementation(lambda: done())
    spy_on(temple_module, 'shop_at_razmire').mock_implementation(lambda order: lambda log: done(False))
    temple = Temple(Supplies(s.log), lambda: done())
    order = Record({'items': [Record({'id': 960, 'qty': 2})]})
    outcome = yield from temple._shop(order)
    assert not outcome and temple.resupply_reason == 'coins for temple supplies exhausted'


def unavailable_ashes():
    from bots.shades_of_mortton.serum import prepare_serum, local_ashes_available, fires
    s = world()
    attacks = []
    s.npc('Afflicted', ['Attack'], effect=lambda op: attacks.append(op))
    supply = Supplies(s.log)
    outcome = yield from prepare_serum(supply, False)
    assert not outcome and not attacks and s.ticks == 0
    assert s.logged('returning for supplies')
    fires.add(supply)
    assert local_ashes_available(supply)
    fires.discard(supply)
    s.on_ground(592, 'Ashes')
    assert local_ashes_available(supply)
    s.ground.clear()
    s.item(590, 'Tinderbox')
    s.item(1513, 'Magic logs')
    assert local_ashes_available(supply)


def ready_serum_does_not_require_a_gibberish_conversation():
    from rs2004.quests.defs.mortton.areas import SM_NPC
    for permanent in [False, True]:
        s = world()
        calls = []
        s.npc(SM_NPC.RAZMIRE_AFFLICTED, ['Talk-to'], effect=lambda op: calls.append('talk') or True)
        spy_on(temple_module, 'serum_vial_id').mock_return_value(None if permanent else 3410)
        spy_on(temple_module, 'perm_serum_vial_id').mock_return_value(3416 if permanent else None)
        spy_on(Temple, '_apply_temporary').mock_implementation(lambda: done(calls.append('temporary') or True))
        spy_on(Temple, '_apply_permanent').mock_implementation(lambda: done(calls.append('permanent') or True))
        temple = Temple(Supplies(s.log))
        outcome = yield from temple._wake()
        assert outcome and calls == ['permanent' if permanent else 'temporary']


def no_serum_checks_existing_cure_without_applying_any():
    from rs2004.quests.defs.mortton.areas import SM_NPC
    s = world()
    calls = []
    spy_on(temple_module, 'serum_vial_id').mock_return_value(None)
    spy_on(temple_module, 'perm_serum_vial_id').mock_return_value(None)
    spy_on(chat_dialog, 'can_continue').mock_return_value(True)

    def talk(op):
        calls.append(op)
        s.npcs = []
        s.npc(SM_NPC.RAZMIRE, ['Talk-to'])
        return True

    s.npc(SM_NPC.RAZMIRE_AFFLICTED, ['Talk-to'], effect=talk)
    spy_on(temple_module, 'drive_once').mock_implementation(lambda *args: done())
    temple = Temple(Supplies(s.log))
    outcome = yield from temple._wake()
    assert outcome and calls == ['Talk-to']


def shop_recovers_a_shared_cured_appearance_with_bounded_retries():
    from bots.shades_of_mortton.shop import MorttonShop
    from bots.shades_of_mortton import shop as shop_module
    from rs2004.quests.defs.mortton.areas import SM_NPC
    for available in [True, False]:
        s = world()
        opened, talking, attempts, wakes = [False], [False], [], []
        spy_on(shop, 'is_open').mock_implementation(lambda: opened[0])
        spy_on(chat_dialog, 'is_open').mock_implementation(lambda: talking[0])
        spy_on(chat_dialog, 'can_continue').mock_return_value(False)

        def trade(op):
            attempts.append(op)
            opened[0] = available and len(attempts) == 2
            talking[0] = not opened[0]
            return True

        def dismiss(*args):
            talking[0] = False
            return True
            yield

        s.npc(SM_NPC.RAZMIRE, ['Trade-General-Store'], effect=trade)
        spy_on(shop_module, 'drive_once').mock_implementation(dismiss)
        port = MorttonShop(Supplies(s.log), lambda: done(wakes.append(True) or True))
        outcome = yield from port.open()
        assert outcome == available and len(wakes) == (2 if available else 3)
        assert attempts == ['Trade-General-Store'] * (2 if available else 3)
        assert not talking[0]


test('one-dose prayer potion verifies empty vial and increased prayer', prayer_dose)
test('opt-in alchemy verifies item, runes and exact coin receipt', alchemy)
test('baseline loot and disabled alchemy never consume runes', protect_owned_loot)
test('interrupted wall work resumes from acknowledged sanctity and reports exhausted materials', interrupted_repair)
test('unaffordable temple orders request bank resupply', missing_shop_money)
test('missing ashes source requests resupply before starting a tarromin hunt', unavailable_ashes)
test('ready temporary and permanent serum bypass the preliminary afflicted conversation', ready_serum_does_not_require_a_gibberish_conversation)
test('no serum still checks whether permanent access is already available', no_serum_checks_existing_cure_without_applying_any)
test('shared Razmire appearance cannot turn gibberish dialogue into shop access or unbounded retries', shop_recovers_a_shared_cured_appearance_with_bounded_retries)


def shop_retries_unsettled_wake_or_silent_trade():
    from bots.shades_of_mortton.shop import MorttonShop
    from rs2004.quests.defs.mortton.areas import SM_NPC
    for mode in ['wake', 'silent', 'refused', 'never']:
        s = world()
        opened, wakes, trades = [False], [], []
        spy_on(shop, 'is_open').mock_implementation(lambda: opened[0])
        spy_on(chat_dialog, 'is_open').mock_return_value(False)
        spy_on(chat_dialog, 'can_continue').mock_return_value(False)
        def wake():
            wakes.append(True)
            return mode != 'never' and (mode != 'wake' or len(wakes) > 1)
            yield
        def trade(op):
            trades.append(op)
            opened[0] = mode == 'wake' or len(trades) > 1
            return mode != 'refused' or len(trades) > 1
        s.npc(SM_NPC.RAZMIRE, ['Trade-General-Store'], effect=trade)
        port = MorttonShop(Supplies(s.log), wake)
        result = yield from port.open()
        assert result == (mode != 'never')
        assert len(wakes) == (3 if mode == 'never' else 2)
        assert len(trades) == (0 if mode == 'never' else (1 if mode == 'wake' else 2))


test('shop recovery bounds unsettled cure and silent or refused trade attempts', shop_retries_unsettled_wake_or_silent_trade)


def temporary_cure_requires_own_dose_receipt():
    from rs2004.quests.defs.mortton.areas import SM_NPC
    for received in [False, True]:
        s = world()
        s.npc(SM_NPC.RAZMIRE, ['Talk-to', 'Trade-General-Store'])
        calls = []
        def apply(npc):
            calls.append(npc.name)
            if received:
                s.take(3410)
                s.item(3412, 'Serum 207 (2)')
            return True
        s.item(3410, 'Serum 207 (3)', on_use=apply)
        spy_on(temple_module, 'serum_vial_id').mock_return_value(3410)
        spy_on(temple_module, 'perm_serum_vial_id').mock_return_value(None)
        spy_on(chat_dialog, 'is_open').mock_return_value(False)
        spy_on(chat_dialog, 'can_continue').mock_return_value(False)
        temple = Temple(Supplies(s.log))
        result = yield from temple._wake()
        assert result == received
        assert calls == [SM_NPC.RAZMIRE], 'shared cured appearance must not skip our dose'
        assert (temple._temporary_until > _core.step_time()) == received


test('temporary cure requires the player dose receipt even when another player changed the NPC face', temporary_cure_requires_own_dose_receipt)

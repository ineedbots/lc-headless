"""The pure halves of rs2b0t's test/scripts/AutoFighter/bigBones.test.ts (MIT, see thirdparty/rs2b0t), on spec.py's
describe, test and expect. The rest of AutoFighter's tests, and bigBones' task cases, stub the client's facades, which
pocketpy can't."""

from bots.autofighter.data import wants_auto_fighter_loot
from bots.auto_fighter import should_keep_bank_item

test('Big bones stay untouched by default and with only regular burial enabled', lambda: [
    expect(wants_auto_fighter_loot('Big bones', [], True)).to_be(False),
    expect(should_keep_bank_item('Big bones', 532, 'Trout', True, [], [], True)).to_be(False),
])

test('the Big bones option forces their loot and protects them during banking independently', lambda: [
    expect(wants_auto_fighter_loot('Big bones', [], False, True)).to_be(True),
    expect(wants_auto_fighter_loot('Bones', [], False, True)).to_be(False),
    expect(wants_auto_fighter_loot('Dragon bones', [], True, True)).to_be(False),
    expect(should_keep_bank_item('Big bones', 532, 'Trout', True, [], [], False, True)).to_be(True),
    expect(should_keep_bank_item('Bones', 526, 'Trout', True, [], [], False, True)).to_be(False),
])

test('banking deposits noted regular and Big bones even when burial is enabled', lambda: [
    expect(should_keep_bank_item('Bones', 527, 'Trout', True, [], [], True, True)).to_be(False),
    expect(should_keep_bank_item('Big bones', 533, 'Trout', True, [], [], True, True)).to_be(False),
    expect(should_keep_bank_item('Bones', 526, 'Trout', True, [], [], True, True)).to_be(True),
    expect(should_keep_bank_item('Big bones', 532, 'Trout', True, [], [], True, True)).to_be(True),
])
def recovered_arrow_reload():
    from bots.auto_fighter import ReequipGear
    from rs2004 import execution
    state = Fake(worn=2, dispatched=0)
    bot = Fake(style='range', ammo='Bronze arrow', tracked_gear=[], resume_attack=False, status='',
               wielded_ammo=lambda: state.worn, restock_threshold=lambda: 20, log=lambda message: None)
    def wield(op):
        state.dispatched += 1
        state.worn = 32
        return op == 'Wield'
    arrow = Fake(actions=lambda: ['Wield'], interact=wield)
    spy_on(inventory, 'count', lambda name: 30)
    spy_on(inventory, 'first', lambda name: arrow)
    spy_on(equipment, 'contains', lambda name: True)
    spy_on(bank, 'is_open', lambda: False)
    patch(execution, 'delay_until', instant_until)
    gear = ReequipGear(bot)
    expect(gear.validate()).to_be(True)
    yield from gear.execute()
    expect(state.dispatched).to_be(1)
    expect(state.worn).to_be(32)
    expect(bot.resume_attack).to_be(True)
    expect(gear.reload_due()).to_be(False)


test('recovered arrows reload a partially filled quiver and resume combat', recovered_arrow_reload)


def full_pack_recovers_ammo():
    from bots.auto_fighter import LootDrops
    bot = Fake(style='range', ammo='Bronze arrow', leash=12, anchor=Tile(3200, 3200, 0),
               solve_clue=Fake(can_loot=lambda item_id, tile: True), is_loot=lambda name: True,
               is_avoided_herb=lambda item_id: False, combat_active=lambda: False)
    arrow = Fake(id=882, name='Bronze arrow', tile=lambda: Tile(3200, 3200, 0), distance=lambda: 0, actions=lambda: ['Take'])
    junk = Fake(id=526, name='Bones', tile=lambda: Tile(3200, 3200, 0), distance=lambda: 0, actions=lambda: ['Take'])
    spy_on(inventory, 'is_full', lambda: True)
    spy_on(inventory, 'contains', lambda name: True)
    spy_on(ground_items, 'query', lambda: FakeQuery([junk, arrow]))
    spy_on(reachability, 'walkable', lambda tile: True)
    loot = LootDrops(bot)
    expect(loot._find()).to_be(arrow)
    expect(loot.validate()).to_be(True)
    spy_on(inventory, 'contains', lambda name: False)
    expect(loot._find()).to_be_null()


test('a full pack only recovers arrows into an existing inventory stack', full_pack_recovers_ammo)

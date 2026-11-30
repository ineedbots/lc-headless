"""P3 quest item identity, purchase alternatives and acknowledged recovery."""

import rs2004.quests.defs.heroquest.blackarm as blackarm
import rs2004.quests.barcrawl.run_barcrawl as crawl
import rs2004.quests.defs.digsite.supplies as dig
import rs2004.quests.defs.familycrest.chronozon as cz
from rs2004.catalogs.record import Record
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.quests.armour import quest_rune_legs
from rs2004.quests.engine.types import QuestSnapshot
from rs2004.quests.exec.steps import execute_step
from rs2004.quests.gear import quest_loadout, quest_worn_gear
from rs2004.trade import shop


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def alternate_buy(stock, delivered):
    def check():
        scene = Scene(Tile(3200, 3200, 0))
        preferred_stock = stock
        receives = delivered
        scene.item(995, 'Coins', count=200000)
        orders = []
        spy_on(shop, 'open', impl=answer(True))
        spy_on(shop, 'close', impl=answer(True))
        spy_on(shop, 'stock', returns=[Fake(name='Rune platelegs', count=preferred_stock)])

        def buy(name, qty):
            orders.append(name)
            if receives:
                scene.item(1079 if name == 'Rune platelegs' else 1093, name)
            return True
            yield

        spy_on(shop, 'buy', impl=buy)
        step = Record({'kind': 'buy', 'item': 'Rune platelegs', 'alternative': 'Rune plateskirt',
                       'qty': 1, 'est_gp': 100000,
                       'shop': Record({'npc': 'Scavvo', 'anchor': scene.at})})
        expect(run_wait(execute_step(step, [], scene.log))).to_be(receives)
        expect(orders).to_equal(['Rune platelegs' if preferred_stock > 0 else 'Rune plateskirt'])
    return check


test('a stocked preferred item wins over its alternative', alternate_buy(1, True))
test('an empty preferred stock buys and acknowledges the alternative', alternate_buy(0, True))
test('a queued alternative purchase without an inventory delta fails', alternate_buy(0, False))


def rune_leg_priority():
    snap = QuestSnapshot(inv={}, inv_ids={}, worn=set(), worn_ids=set(), bank={}, bank_ids={1079: 1}, bank_known=True)
    snap.inv_ids[1093] = 1
    expect(quest_rune_legs(snap, 'Leather chaps')).to_be_null()
    expect(quest_rune_legs(snap, 'Rune platelegs').id).to_be(1093)
    snap.worn_ids.add(1079)
    expect(quest_rune_legs(snap, 'Rune plateskirt').id).to_be(1079)
    snap.worn_ids.clear()
    snap.inv_ids.clear()
    snap.bank_known = False
    expect(quest_rune_legs(snap, 'Rune plateskirt').id).to_be(1093)
    stub(quest_loadout, current=Fake(worn={'legs': 'Rune platelegs', 'torso': 'Rune chainbody'}))
    snap.inv_ids[1093] = 1
    expect(quest_worn_gear(snap)['legs']).to_be('Rune plateskirt')
    expect(quest_loadout.current.worn['legs']).to_be('Rune platelegs')


test('rune legs prefer worn then carried then a known bank without mutating the loadout', rune_leg_priority)


def finished_card():
    scene = Scene(Tile(3200, 3200, 0))
    reads = []

    def read(op):
        reads.append(op)
        scene.say('You are too drunk to be able to read the barcrawl card.')

    scene.item(455, crawl.BARCRAWL_CARD, actions=['Read'], effect=read)
    progress = run_wait(crawl.read_card(scene.log))
    expect(progress.done).to_be(True)
    expect(reads).to_equal(['Read'])
    expect(scene.clock < 5000).to_be(True)


test('the completed barcrawl response stops read retries immediately', finished_card)


def tray_respawn():
    scene = Scene(dig.DIG_TILE.TRAY_SPAWN_STAND)

    def appears():
        scene.on_ground(dig.DIG_ID.TRAY_EMPTY, 'Panning tray')

    scene.later(lambda: None)
    scene.later(lambda: None)
    scene.later(appears)
    expect(run_wait(dig.take_panning_tray(scene.log))).to_be(True)
    expect(scene.has(dig.DIG_ID.TRAY_EMPTY)).to_be(True)
    expect(scene.at).to_equal(dig.DIG_TILE.TRAY_SPAWN_STAND)


test('the panning tray can respawn after the first two scene ticks', tray_respawn)


def antipoison_acknowledgement():
    scene = Scene(cz.SAFESPOT)
    patch(cz, 'last_drink', -80000)
    dose = scene.item(cz.ANTIPOISON_IDS[0], 'Antipoison(4)', actions=['Drink'])
    expect(run_wait(cz.drink_antipoison(scene.log))).to_be(False)
    expect(cz.last_drink).to_be(-80000)
    scene.take(dose.id)

    def consumed(op):
        scene.take(cz.ANTIPOISON_IDS[0])
        scene.item(cz.ANTIPOISON_IDS[1], 'Antipoison(3)')

    scene.item(cz.ANTIPOISON_IDS[0], 'Antipoison(4)', actions=['Drink'], effect=consumed)
    expect(run_wait(cz.drink_antipoison(scene.log))).to_be(True)
    expect(cz.last_drink).to_be(scene.clock)


test('antipoison immunity starts only after an acknowledged dose change', antipoison_acknowledgement)


def spider_stands():
    scene = Scene(cz.SAFESPOT)
    threats = [cz.SAFESPOT]
    chosen = cz.stand_for(None, threats)
    expect(cz.clearance(chosen, threats) > 2).to_be(True)
    scene.at = chosen
    expect(cz.stand_for(None, threats)).to_equal(chosen)
    scene.npc('Poison spider', id=134, tile=chosen)
    expect(cz.on_safespot()).to_be(False)


test('a roaming spider invalidates a stand and selects a clear south-side alternative', spider_stands)



def clear_walk_outcomes():
    scene = Scene(Tile(3093, 9952, 0))
    spy_on(cz.event_signal, 'pending', returns=False)
    expect(run_wait(cz.walk_clear(cz.SAFESPOT, scene.log))).to_be(True)
    scene.walk_ok = False
    stub(cz.traversal, last_outcome='failed')
    expect(run_wait(cz.walk_clear(cz.SAFESPOT, scene.log))).to_be(False)
    stub(cz.traversal, last_outcome='unreachable')
    before = len(scene.walks)
    expect(run_wait(cz.walk_clear(cz.SAFESPOT, scene.log))).to_be(False)
    expect(len(scene.walks) - before).to_be(3)
    spy_on(cz.event_signal, 'pending', returns=True)
    before = len(scene.walks)
    expect(run_wait(cz.walk_clear(cz.SAFESPOT, scene.log))).to_be(False)
    expect(len(scene.walks)).to_be(before)


test('spider-avoiding walks retry only unreachable routes and stop on interruption', clear_walk_outcomes)


def casting_geometry():
    scene = Scene(cz.SAFESPOT)
    demon = Fake(size=3, tile=lambda: Tile(3089, 9940, 0))
    sight = spy_on(cz.reachability, 'line_of_sight', returns=True)
    expect(cz.can_cast_from(cz.SAFESPOT, demon)).to_be(True)
    expect(cz.can_cast_from(Tile(3089, 9940, 0), demon)).to_be(False)
    expect(cz.can_cast_from(Tile(3089, 9920, 0), demon)).to_be(False)
    sight.mock_return_value(False)
    expect(cz.can_cast_from(cz.SAFESPOT, demon)).to_be(False)
    expect(cz.stand_for(demon, [])).to_equal(cz.SAFESPOT)
    expect(cz.stand_for(None, list(cz.STANDS)) in cz.STANDS).to_be(True)


test('firing stands require a clear ray and distance outside the demon footprint', casting_geometry)


def retaliation_contract():
    scene = Scene(cz.SAFESPOT)
    state = {'on': True}
    spy_on(game, 'auto_retaliate_on', impl=lambda: state['on'])
    toggle = spy_on(game, 'set_auto_retaliate', returns=False)
    fight = spy_on(cz, 'run_fight', impl=answer(True))
    expect(run_wait(cz.fight_chronozon(scene.log))).to_be(False)
    expect(len(fight.calls)).to_be(0)
    toggle.mock_return_value(True)
    expect(run_wait(cz.fight_chronozon(scene.log))).to_be(False)
    expect(len(fight.calls)).to_be(0)

    def set_mode(on):
        state['on'] = on
        return True

    toggle.mock_implementation(set_mode)
    expect(run_wait(cz.fight_chronozon(scene.log))).to_be(True)
    expect(state['on']).to_be(False)
    expect(run_wait(cz.fight_chronozon(scene.log))).to_be(True)
    expect(state['on']).to_be(False)
    scene.at = Tile(3200, 3200, 0)
    state['on'] = True
    expect(run_wait(cz.fight_chronozon(scene.log))).to_be(True)
    expect(state['on']).to_be(True)


test('retaliation must disable before fighting and is restored only outside the lair', retaliation_contract)



def world_approach_before_local_walk():
    scene = Scene(Tile(3279, 3505, 0))
    approaches = []
    spy_on(cz.event_signal, 'pending', returns=False)

    def approach(tile, radius=2, attempts=1, timeout_ms=0, log=None):
        approaches.append((tile, radius, timeout_ms))
        scene.at = tile
        return True
        yield

    spy_on(cz.traversal, 'walk_resilient', impl=approach)
    expect(run_wait(cz.take_safespot(scene.log))).to_be(True)
    expect(approaches).to_equal([(cz.GATE_APPROACH, 0, 300000)])
    expect(scene.at in cz.STANDS).to_be(True)


test('a distant Chronozon trip gets its world-route budget before local spider avoidance', world_approach_before_local_walk)



def blocked_row():
    scene = Scene(blackarm.HERO_TILE.CABINET_STAND)
    expect(blackarm.blocking_guard()).to_be_null()
    grip = scene.npc('Grip', id=blackarm.HERO_NPC.GRIP, tile=Tile(2777, 3196, 0))
    scene.npc('Pirate Guard', ['Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2776, 3197, 0))
    expect(blackarm.blocking_guard()).to_be_null()
    blocker = scene.npc('Pirate Guard', ['Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2777, 3197, 0))
    expect(blackarm.blocking_guard()).to_be(blocker)
    scene.npcs.remove(grip)
    scene.npc('Grip', id=blackarm.HERO_NPC.GRIP, tile=blackarm.HERO_TILE.GRIP_LURE)
    expect(blackarm.blocking_guard()).to_be_null()


test("only a pirate guard on Grip's remaining column blocks the lure", blocked_row)


def guard_recovery(mode):
    def check():
        scene = Scene(blackarm.HERO_TILE.CABINET_STAND)
        result_mode = mode
        spy_on(blackarm.event_signal, 'pending', returns=result_mode == 'interrupted')
        spy_on(game, 'facing', returns=None)
        target = scene.npc('Pirate Guard', ['Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2777, 3197, 0))
        attacks = []

        def attacked(op):
            attacks.append(op)
            if result_mode == 'cleared':
                scene.npcs.remove(target)
            return result_mode != 'refused'

        stub(target, interact=attacked)
        if result_mode != 'only_guard':
            scene.npc('Pirate Guard', ['Talk-to', 'Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2778, 3194, 0))
        expect(run_wait(blackarm.clear_lure_guard(target, scene.log))).to_be(result_mode == 'cleared')
        if result_mode in ['only_guard', 'interrupted']:
            expect(attacks).to_equal([])
        if result_mode == 'timeout':
            expect(scene.clock >= 40000).to_be(True)
    return check


test('a blocking guard can be cleared while a cabinet witness remains', guard_recovery('cleared'))
test('the only nearby cabinet guard is preserved', guard_recovery('only_guard'))
test('a refused guard attack fails the recovery', guard_recovery('refused'))
test('a pending event prevents the guard attack', guard_recovery('interrupted'))
test('an uncleared guard times out without pretending the row is free', guard_recovery('timeout'))


def guard_recovery_changes(mode):
    def check():
        scene = Scene(blackarm.HERO_TILE.CABINET_STAND)
        scenario = mode
        target = scene.npc('Pirate Guard', ['Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2777, 3197, 0))
        witness = scene.npc('Pirate Guard', ['Talk-to'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2778, 3194, 0))
        attacks = []
        state = {'pending': False, 'upkeep': 0}
        spy_on(blackarm.event_signal, 'pending', impl=lambda: state['pending'])
        spy_on(game, 'facing', returns=None)

        def upkeep():
            state['upkeep'] += 1
            if scenario == 'event':
                state['pending'] = True
            elif scenario == 'lost' and state['upkeep'] == 2:
                scene.npcs.remove(witness)
            yield from blackarm.execution.delay_ticks(1)

        def attack(op):
            attacks.append(op)
            if scenario == 'moved':
                scene.npcs.remove(target)
            return True

        spy_on(blackarm.sustain, 'run', impl=upkeep)
        stub(target, interact=attack)
        if scenario == 'moved':
            # The witness remains near the cabinet even when combat moves us.
            scene.at = Tile(2777, 3201, 0)
        elif scenario == 'far':
            # Nearby to us does not mean nearby to the cabinet.
            scene.at = Tile(2777, 3201, 0)
            stub(witness, tile=lambda: Tile(2777, 3203, 0))
        expect(run_wait(blackarm.clear_lure_guard(target, scene.log))).to_be(scenario == 'moved')
        expect(attacks).to_equal(['Attack'] if scenario in ['moved', 'lost'] else [])
    return check


test('an event arriving during upkeep prevents a guard attack', guard_recovery_changes('event'))
test('losing the cabinet witness stops further guard attacks', guard_recovery_changes('lost'))
test('combat movement keeps a witness measured from the cabinet', guard_recovery_changes('moved'))
test('a guard near the fighter but far from the cabinet is not a witness', guard_recovery_changes('far'))



def quest_reach_budget():
    import _core
    import rs2004.quests.defs.ikov.supplies as ikov
    import rs2004.quests.defs.impcatcher as imp
    spy_on(game, 'tile', returns=Tile(3000, 3000, 0))
    probes = spy_on(_core, 'local_reach', returns='[true]')
    # Use the real Python boundary, rather than mocking away validation.
    expect(ikov.scene_reachable(Tile(3000, 3000, 0))).to_be(True)
    expect(imp.scene_reachable(Tile(3000, 3000, 0))).to_be(True)
    expect(ikov.REACH_STEPS).to_be(10816)
    expect(imp.REACH_STEPS).to_be(10816)


test('quest reach queries fit the native scene budget instead of raising on live targets', quest_reach_budget)



def lure_after_clearing_guard():
    scene = Scene(blackarm.HERO_TILE.CABINET_STAND)
    spy_on(blackarm.event_signal, 'pending', returns=False)
    spy_on(game, 'facing', returns=None)
    grip = scene.npc('Grip', id=blackarm.HERO_NPC.GRIP, tile=Tile(2777, 3196, 0))
    blocker = scene.npc('Pirate Guard', ['Attack'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2777, 3197, 0))
    witness = scene.npc('Pirate Guard', ['Talk-to'], id=blackarm.HERO_NPC.PIRATE_GUARD, tile=Tile(2778, 3194, 0))

    def defeat(op):
        scene.npcs.remove(blocker)
        return True

    def summon(op):
        stub(grip, tile=lambda: blackarm.HERO_TILE.GRIP_LURE)
        scene.on_ground(blackarm.HERO_ID.GRIP_KEYS, 'Keyring')

    stub(blocker, interact=defeat)
    scene.loc('Cabinet', ['Search'], id=blackarm.HERO_LOC.CABINET_OPEN, effect=summon)
    expect(run_wait(blackarm.lure_grip_and_take_keyring(scene.log))).to_be(True)
    expect(scene.has(blackarm.HERO_ID.GRIP_KEYS)).to_be(True)
    expect(witness in scene.npcs).to_be(True)
    expect(blocker in scene.npcs).to_be(False)
    expect(scene.walks[-1]).to_equal(blackarm.HERO_TILE.CABINET_STAND)


test('the lure returns to the cabinet after clearing its blocker and takes the shared keyring', lure_after_clearing_guard)

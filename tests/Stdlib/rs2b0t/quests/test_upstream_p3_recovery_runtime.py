"""Acknowledged quest recovery when supplies, threats and production change mid-leg."""

import rs2004.quests.defs.familycrest.chronozon as cz
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.quests.exec import wool


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def poisoned_crest_drop():
    scene = Scene(cz.SAFESPOT)
    spy_on(cz.event_signal, 'pending', returns=False)
    stub(cz, last_drink=-80000)
    scene.npc('Chronozon', ['Attack'], id=cz.FC_NPC.CHRONOZON_NPC_ID, tile=Tile(3089, 9934, 0))
    dose = scene.item(cz.ANTIPOISON_IDS[0], 'Antipoison(4)', actions=['Drink'])
    drinks = []

    def drink(op):
        index = cz.ANTIPOISON_IDS.index(dose.id)
        dose._fields['id'] = cz.ANTIPOISON_IDS[index + 1]
        drinks.append(op)
        return True

    def take(op):
        scene.item(cz.FC_ID.CREST_FROM_CHRONOZON, 'Crest part')
        scene.ground = []
        scene.say('You have been poisoned!')
        return True

    casts = []

    def cast(spell, state, log):
        casts.append(spell)
        if len(casts) == 1:
            scene.say('You have been poisoned!')
        if len(casts) == 4:
            scene.on_ground(cz.FC_ID.CREST_FROM_CHRONOZON, 'Crest part', tile=cz.SAFESPOT, effect=take)
            scene.npc('Poison spider', id=134, tile=cz.SAFESPOT)
        return 'landed'
        yield

    stands = []

    def retreat(log):
        stands.append(scene.at)
        scene.npcs = [npc for npc in scene.npcs if npc.id != 134]
        return True
        yield

    stub(dose, interact=drink)
    spy_on(cz, 'take_safespot', impl=retreat)
    spy_on(cz, '_cast_blast', impl=cast)
    expect(run_wait(cz.run_fight(scene.log))).to_be(True)
    expect(scene.has(cz.FC_ID.CREST_FROM_CHRONOZON)).to_be(True)
    expect(casts).to_equal(cz.BLASTS)
    expect(drinks).to_equal(['Drink', 'Drink'])
    expect(len(stands)).to_be(2)
    expect(scene.logged('demon reaches the safespot')).to_be(True)


test('poison is cured during blasts and after a guarded crest pickup, with an unsafe drop deferred', poisoned_crest_drop)


def blocked_spider_reposition():
    scene = Scene(Tile(3089, 9935, 0))
    scene.npc('Poison spider', id=134, tile=scene.at)
    spy_on(cz, 'clear_attacker', impl=answer(False))
    spy_on(cz, 'take_safespot', impl=answer(False))
    casts = spy_on(game, 'cast_on_npc', returns=True)
    state = Record({'safespot': False})
    expect(run_wait(cz._cast_blast('Fire blast', state, scene.log))).to_be('blocked')
    expect(casts.calls).to_equal([])


test('an uncleared spider blocks a blast when no replacement stand can be reached', blocked_spider_reposition)


def failed_local_stand():
    scene = Scene(cz.SAFESPOT)
    scene.npc('Poison spider', id=134, tile=scene.at)
    scene.walk_ok = False
    stub(cz.traversal, last_outcome='failed')
    spy_on(cz.event_signal, 'pending', returns=False)
    expect(run_wait(cz.take_safespot(scene.log))).to_be(False)
    expect(scene.logged('could not take the safespot')).to_be(True)


test('failed local movement does not claim that a safer firing stand was reached', failed_local_stand)


def missing_wheel_after_arrival():
    scene = Scene(Tile(3000, 3000, 1))
    scene.item(1737, 'Wool')
    spy_on(chat_dialog, 'is_make_menu', returns=False)
    expect(run_wait(wool.spin_all_wool(scene.at, scene.log))).to_be(False)
    expect(scene.ticks).to_be(2)
    expect(scene.has(1737)).to_be(True)


test('a successful walk without a wheel still fails after bounded scene retries', missing_wheel_after_arrival)


def progressing_wool_batch():
    scene = Scene(Tile(3000, 3000, 1))
    scene.item(1737, 'Wool', count=2)
    spy_on(chat_dialog, 'is_make_menu', returns=True)

    def finish():
        scene.take(1737)
        scene.item(1759, 'Ball of wool', count=2)

    def make(name, count):
        scene.later(lambda: None)
        scene.later(finish)
        return True
        yield

    spy_on(chat_dialog, 'make_x', impl=make)
    expect(run_wait(wool.spin_all_wool(scene.at, scene.log))).to_be(True)
    expect(scene.has(1737)).to_be(False)
    expect(scene.has(1759)).to_be(True)


test('an asynchronous wool batch can pause and then consume its remaining wool', progressing_wool_batch)

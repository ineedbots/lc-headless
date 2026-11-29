"""Shades controller, expedition and acknowledged minigame outcomes (rs2b0t, MIT)."""

from rs2004.catalogs.record import Record
from rs2004.execution import event_signal
from rs2004.settings import SettingsBag
from rs2004.mortton.minigame import Minigame, pyre_pillar
from bots.shades_of_mortton.bot import ShadesOfMortton
from bots.shades_of_mortton.expedition import Expedition
import bots.shades_of_mortton.expedition as expedition_module
from bots.shades_of_mortton.supply import Supplies
from bots.shades_of_mortton.combat import CombatSupport
from bots.shades_of_mortton.temple import Temple
from bots.shades_of_mortton import shop as buyback


def result(value=True):
    return value
    yield


def world():
    scene = Scene(Tile(3504, 3275, 0))
    spy_on(event_signal, 'pending').mock_return_value(False)
    spy_on(game, 'scene_ready').mock_return_value(True)
    return scene


def expedition(scene):
    supply = Supplies(scene.log)
    game_port = Record({'pending': lambda: False, 'resume': lambda: result(), 'exit': lambda: result(),
                        'hunt': lambda tier, qty: result(), 'cremate': lambda tier: result(), 'open_chests': lambda tier: result()})
    shop_port = Record({'pending': lambda: False, 'open': lambda: result(), 'budget': lambda id: 100,
                        'refill': lambda id, qty: result(), 'resume': lambda: result()})
    combat = Record({'maintain': lambda: result(), 'stand_down': lambda: result(), 'protected': lambda: False})
    temple = Record({'local_oil': lambda qty: result(), 'resupply_reason': ''})
    loot = Record({'process': lambda baseline, alch: result()})
    spy_on(expedition_module, 'note_id').mock_implementation(lambda id: {1513: 1514, 3448: 3449, 379: 380}.get(id))
    spy_on(shop, 'close').mock_implementation(lambda: result())
    return Expedition(supply, game_port, shop_port, combat, loot, Record({'prayer': False, 'alch': False}), temple)


def phases():
    s = world()
    s.item(379, 'Lobster', 4)
    s.item(1514, 'Magic logs', 8)
    x = expedition(s)
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'oil', str([outcome, x.phase, x.reason])
    s.item(3430, 'Sacred oil(4)')
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'hunt', str([outcome, x.phase, x.reason])
    def hunt(tier, qty):
        assert tier == 0 and qty == 1
        s.item(3396, 'Loar remains')
        return result()
    x._game.hunt = hunt
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'burn', str([outcome, x.phase, x.reason])
    def refill(id, qty):
        assert id == 1513
        s.item(id, 'Magic logs')
        return result()
    x._shop.refill = refill
    def douse(qty):
        assert qty == 1
        s.take(1513)
        s.take(3430)
        s.item(3448, 'Magic pyre logs')
        return result()
    spy_on(x._supply, 'douse').mock_implementation(douse)
    def burn(tier):
        s.take(3396)
        s.take(3448)
        s.item(3450, 'Bronze key red')
        return result()
    x._game.cremate = burn
    outcome = yield from x.step()
    assert outcome == 'continue'
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'chests', str([outcome, x.phase, x.reason, x._failures, [(i.id, i.count) for i in s.pack]])
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'dispose', str([outcome, x.phase, x.reason])
    outcome = yield from x.step()
    assert outcome == 'continue' and x.cycles == 1, str([outcome, x.phase, x.reason, x.cycles])


def pressure_and_pending():
    s = world()
    x = expedition(s)
    for i in range(27):
        s.item(379, 'Lobster')
    outcome = yield from x.step()
    assert outcome == 'bank' and x.reason == 'protected loot capacity'
    x.phase = 'chests'
    s.item(3465, 'Silver key red', 2)
    outcome = yield from x.step()
    assert outcome == 'bank' and x.reason == 'chest loot capacity'
    x._game.pending = lambda: True
    x._game.resume = lambda: result(False)
    for i in range(7):
        outcome = yield from x.step()
        assert outcome == 'continue'
    outcome = yield from x.step()
    assert outcome == 'failure'


def silver_and_disposal():
    s = world()
    s.item(379, 'Lobster', 4)
    s.item(3465, 'Silver key red', 2)
    x = expedition(s)
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'chests'
    opened = []
    x._game.open_chests = lambda tier: result(opened.append(tier) or True)
    outcome = yield from x.step()
    assert outcome == 'continue' and x.phase == 'dispose'
    assert opened == [3]
    assert x._baseline.get(3465) == 2
    outcome = yield from x.step()
    assert outcome == 'continue' and x.cycles == 1


def funeral_resume():
    s = world()
    m = Minigame(s.log, lambda: result())
    s.item(590, 'Tinderbox')
    pyre = Tile(3504, 3275, 0)
    pillar = pyre_pillar(pyre, 3)
    m._funeral = Record({'tile': pyre, 'pillar': pillar, 'expires': 49, 'remains': 3404,
                         'burning': True, 'lighting_xp': 0, 'reward_until': 104})
    s.on_ground(3465, 'Silver key', tile=pillar)
    assert m.pending()
    outcome = yield from m.resume()
    assert outcome
    assert not m.pending() and m.stats.burned == 1 and s.has(3465)
    outcome = yield from m.cremate(-1)
    assert not outcome


def chest_resume():
    s = world()
    m = Minigame(s.log, lambda: result())
    m._chest = Record({'id': 3465, 'before': 2, 'paste': 0, 'started': 0})
    s.item(3465, 'Silver key', 1)
    s.item(1941, 'Swamp paste', 10)
    outcome = yield from m.resume()
    assert outcome and m.stats.chests == 1
    assert not m.pending()
    m._chest = Record({'id': 3465, 'before': 1, 'paste': 10, 'started': 0})
    outcome = yield from m.resume()
    assert not outcome
    assert m.stats.chests == 1


def controller_death_and_supply():
    s = world()
    s.wear('Dragon longsword', id=1305).slot = 3
    bot = ShadesOfMortton()
    bot.settings = SettingsBag({})
    stopped = []
    bot.bind_finish(stopped.append)
    bot._died = True
    yield from bot.loop()
    assert 'Death detected' in stopped[0]
    bot._died = False
    bot._needs_bank = True
    spy_on(bot._combat, 'stand_down').mock_implementation(lambda: result())
    spy_on(bot._minigame, 'exit').mock_implementation(lambda: result())
    spy_on(bot._supply, 'bank').mock_implementation(lambda: result())
    bot._supply.stock = {379: 40, 995: 10000, 1513: 40}
    spy_on(Expedition, 'load').mock_implementation(lambda *args: result())
    probe = Expedition(bot._supply, bot._minigame, bot._shop, bot._combat, bot._loot, Record({'prayer': False, 'alch': False}), bot._temple)
    loaded = yield from probe.load()
    assert loaded, 'load fixture did not bind'
    s.stats['woodcutting'] = 1
    yield from bot.loop()
    assert bot._expedition is not None, str([bot.status, stopped, bot._needs_bank, bot._failures, bot._supply.stock])
    bot._expedition = None
    bot._supply.stock = {}
    s.stats['cooking'] = 1
    yield from bot.loop()
    assert '40 cooking' in stopped[-1], str([bot.status, stopped])


def low_health():
    s = world()
    s.stats['hitpoints'] = 30
    support = CombatSupport(Supplies(s.log), lambda: False)
    outcome = yield from support.maintain()
    assert not outcome
    assert not support._running


def local_temple():
    s = world()
    s.item(3430, 'Sacred oil(4)', 2)
    supply = Supplies(s.log)
    temple = Temple(supply)
    outcome = yield from temple.local_oil(8)
    assert outcome
    spy_on(event_signal, 'pending').mock_return_value(True)
    outcome = yield from temple.local_oil(12)
    assert not outcome


def resumed_dungeon():
    s = world()
    s.item(379, 'Lobster', 4)
    s.item(3448, 'Magic pyre logs')
    x = expedition(s)
    calls = []
    x._game.exit = lambda: result(calls.append('exit') or True)
    x._shop.open = lambda: result(calls.append('shop') or True)
    outcome = yield from x.step()
    assert outcome == 'continue' and calls == ['exit', 'shop']
    calls.clear()
    x.phase = 'prepare'
    x._game.exit = lambda: result(False)
    outcome = yield from x.step()
    assert outcome == 'continue' and not calls and x._failures == 1


def travel_food():
    s = world()
    x = expedition(s)
    quantities = {379: 100, 590: 1, 2347: 1, 995: 50000, 1513: 12, 3466: 1, 3404: 5}
    x._supply.stock = {id: count for id, count in quantities.items()}
    spy_on(bank, 'count_by_id').mock_implementation(lambda id: quantities.get(id, 0))
    spy_on(bank, 'set_note_mode').mock_implementation(lambda value: result())
    spy_on(bank, 'close').mock_implementation(lambda: result())
    def withdraw(id, qty):
        quantities[id] = quantities.get(id, 0) - qty
        for i in range(qty if id != 995 else 1):
            s.item(id, str(id), qty if id == 995 else 1)
        return result()
    spy_on(bank, 'withdraw_x_by_id').mock_implementation(withdraw)
    def noted(id, qty):
        quantities[id] -= qty
        s.item({1513: 1514, 379: 380}[id], 'notes', qty)
        return result()
    spy_on(expedition_module, 'withdraw_noted').mock_implementation(noted)
    outcome = yield from x.load()
    assert outcome and inventory.count_by_id(379) == 8
    for i in range(3):
        spoiled = [item for item in s.pack if item.id == 379][0]
        s.pack.remove(spoiled)
    outcome = yield from x._supply.combat_ready()
    assert outcome and inventory.count_by_id(379) == 5
    assert inventory.free() >= 3


test('expedition makes oil, hunts, douses, burns and preserves access key', phases)
test('capacity pressure banks and unfinished transactions exhaust bounded retries', pressure_and_pending)
test('silver chest transitions retain baseline before loot disposal', silver_and_disposal)
test('interrupted burning pyre collects only owned pillar reward', funeral_resume)
test('interrupted chest requires consumed key and received paste', chest_resume)
test('death stops, stocked bank avoids gathering gates, missing food requires cooking', controller_death_and_supply)
test('low health stops combat upkeep and releases reentry guard', low_health)
test('local temple uses carried oil and respects interruption', local_temple)
test('a resumed expedition exits the dungeon before opening village shops', resumed_dungeon)
test('bank loading survives three spoiled lobsters while retaining working pack space', travel_food)

"""P5 production, pack pressure and travel outcomes."""

from bots import smithing_bot as smith
from bots import bank_fletcher as fletcher
from bots import brimhaven_agility as arena
from bots import nature_crafter as rc
from bots.gnome_magic_chopper import needs_bank_trip
from bots.potion_maker import PotionMaker
from rs2004.execution import event_signal
from rs2004.bank_magic import FIRE_STAVES, pick_fire_staff, funded_casts, recipe_batch


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def smith_tools():
    scene = Scene()
    scene.item(1339, 'Steel warhammer')
    bot = smith.SmithingBot()
    bot.product = 'Chainbody'
    expect(bot.bars_needed()).to_be(3)
    expect(bot.hammer_item()).to_be(None)
    hammer = scene.item(2347, 'Hammer')
    expect(bot.hammer_item()).to_be(hammer)
    bot.bar = 'Steel'
    scene.item(2353, 'Steel bar', count=2)
    expect(smith.BankTrip(bot).validate()).to_be(True)
    expect(smith.Smith(bot).validate()).to_be(False)


test('chainbodies need three bars and a finished warhammer cannot serve as the tool', smith_tools)


def carried_strings(mode, count):
    scene = Scene()
    for n in range(count):
        scene.item(1777, 'Bow string')
    bot = fletcher.BankFletcher()
    bot.mode = mode
    bot.material = 'Logs'
    bot.product = 'Short bow'
    bot.empty_reads = {}
    bot.log = scene.log
    finishes = []
    bot.request_finish = lambda reason: finishes.append(reason)
    spy_on(bank, 'ready', returns=True)
    spy_on(bank, 'is_open', returns=True)
    bows = Fake(id=50, name='Shortbow', count=14)
    spy_on(bank, 'items', returns=[bows])
    def withdraw(item, log):
        for n in range(14):
            scene.item(50, 'Shortbow')
        return True
    spy_on(fletcher, 'withdraw_stack', impl=withdraw)
    task = fletcher.BankTrip(bot)
    run_wait(task.withdraw_strings_and_unstrung(bot.string_plan(), False, 'done'))
    expect(bot.pack_count_by_id(50)).to_be(14)
    expect(bot.pack_count_by_id(1777)).to_be(count)
    expect(finishes).to_equal([])
    expect(bot.empty_reads.get('Bow string', 0)).to_be(0)


def final_strings():
    for mode in ['string', 'cut+string']:
        for count in [1, 3, 13, 14]:
            carried_strings(mode, count)


test('both stringing modes load unstrung bows when only carried strings remain', final_strings)


def fruit_pressure():
    scene = Scene()
    for n in range(27):
        scene.item(946, 'Knife')
    scene.item(464, 'Strange fruit')
    expect(needs_bank_trip(Fake(fletch=False, bank=True))).to_be(True)
    expect(needs_bank_trip(Fake(fletch=True, bank=True))).to_be(True)
    scene.pack.pop()
    expect(needs_bank_trip(Fake(fletch=False, bank=True))).to_be(False)


test('fruit filling the final slot banks even before the first magic log', fruit_pressure)


def plank_rows():
    scene = Scene(Tile(2761, 9557, 3))
    edge = arena.Edge(5, 6, 'plank', 1, 'interact', 'Plank', 'Walk-on')
    entries = [scene.loc('Plank', ['Walk-on'], Tile(2764, z, 3)) for z in [9556, 9557, 9558]]
    planks = []
    for z in [9556, 9557, 9558]:
        for x in [2765, 2768]:
            planks.append(scene.loc('Plank', [], Tile(x, z, 3), id=3573 if z == 9558 else 3576))
    expect(arena.intact_plank_entries(edge, entries, planks)).to_equal([entries[2]])
    expect(arena.intact_plank_entries(edge, entries, [])).to_equal([])
    planks.append(scene.loc('Plank', [], Tile(2768, 9558, 3), id=3576))
    expect(arena.intact_plank_entries(edge, entries, planks)).to_equal([])


test('planks require both visible intact outer cells and reject a rebuilt broken row', plank_rows)


def potion_mix():
    scene = Scene()
    spy_on(event_signal, 'pending', returns=False)
    maker = PotionMaker()
    maker.bind_log(scene.log)
    finishes = []
    maker.bind_finish(lambda reason: finishes.append(reason))
    def mix(other):
        scene.pack.remove([i for i in scene.pack if i.id == 249][-1])
        scene.pack.remove(other)
        return True
    for n in range(3):
        scene.item(249, 'Guam leaf', on_use=mix)
        scene.item(227, 'Vial of water')
    expect(run_wait(maker.mix_batch(249, 227, 'guam'))).to_be(True)
    expect(inventory.used()).to_be(0)
    scene.item(249, 'Guam leaf', on_use=lambda other: False)
    scene.item(227, 'Vial of water')
    expect(run_wait(maker.mix_batch(249, 227, 'guam'))).to_be(False)
    expect(finishes).to_equal(['could not mix guam'])
    spy_on(event_signal, 'pending', returns=True)
    expect(run_wait(maker.mix_batch(249, 227, 'guam'))).to_be(False)
    expect(finishes).to_equal(['could not mix guam'])


test('mixing reacquires consumed slots, bounds refusals and yields to events', potion_mix)


def potion_five_pairs():
    scene = Scene()
    spy_on(event_signal, 'pending', returns=False)
    maker = PotionMaker()
    maker.bind_log(scene.log)
    pairs = []
    for index in range(7):
        herb = scene.item(249, 'Guam leaf')
        vial = scene.item(227, 'Vial of water')
        pairs.append((herb, vial))
    calls = []
    def mix(vial):
        calls.append(vial)
        return True
    for herb, vial in pairs:
        herb.use_on = mix
    def resolve(cond, timeout_ms=6000):
        count = len(calls)
        expect(count).to_be(5 if len(scene.pack) == 14 else 2)
        for _ in range(count):
            scene.pack.remove([item for item in scene.pack if item.id == 249][0])
            scene.pack.remove([item for item in scene.pack if item.id == 227][0])
        calls.clear()
        return cond()
        yield
    patch(execution, 'delay_until', resolve)
    expect(run_wait(maker.mix_batch(249, 227, 'guam'))).to_be(True)
    expect(len(scene.pack)).to_be(0)


test('potion mixing dispatches five distinct pairs before waiting for the inventory update', potion_five_pairs)


def rc_notes():
    scene = Scene(Tile(2464, 4830, 0))
    scene.item(1437, 'Rune essence', count=300)
    bot = Fake(conf=rc.RUNES['Law runes'], mode='Solo', stay_in_altar=False, bank_trip_due=lambda: False)
    expect(rc.CraftNatures(bot).validate()).to_be(False)
    expect(rc.ExitTemple(bot).validate()).to_be(True)
    expect(rc.in_rune_temple(game.tile(), bot.conf)).to_be(True)
    expect(rc.plan_store_step(0, 300, 0, 27)).to_equal(('sell', 27))
    expect(rc.short_route_withdraw(0, 100, 27)).to_be(25)
    scene.here = Tile(3093, 3243, 0)
    spy_on(game, 'tile', returns=scene.here)
    spy_on(trade, 'active', returns=False)
    expect(rc.BankRestock(bot).validate()).to_be(True)
    scene.item(1436, 'Rune essence')
    expect(rc.BankRestock(bot).validate()).to_be(True)
    scene.item(1458, 'Law talisman')
    expect(rc.BankRestock(bot).validate()).to_be(False)


test('solo law recognizes its altar, rejects notes as craft input and acquires an owned talisman', rc_notes)


def magic_funding():
    from bots.superheater import Superheater, bars_per_trip, recipe_for_bar, withdraw_set, EnsureGear
    from bots.alcher import Alcher, EnsureGear as AlchGear
    scene = Scene()
    expect(pick_fire_staff(lambda name: True)).to_be('Staff of fire')
    expect(pick_fire_staff(lambda name: name == 'Fire battlestaff')).to_be('Fire battlestaff')
    expect(pick_fire_staff(lambda name: False)).to_be(None)
    expect('Mystic lava staff' in FIRE_STAVES).to_be(True)
    expect(funded_casts(10)).to_be(10)
    expect(funded_casts(10, 7, 4)).to_be(1)
    expect(funded_casts(10, 3, 4)).to_be(0)
    steel = recipe_for_bar('Steel')
    expect(recipe_batch(steel.ingredients, 27, 27, lambda name: 5 if name == 'Iron ore' else 9)).to_be(4)
    expect(recipe_batch(steel.ingredients, 1, 27, lambda name: 100)).to_be(1)
    expect(recipe_batch(steel.ingredients, 10, 27, lambda name: 0)).to_be(0)
    expect(bars_per_trip(recipe_for_bar('Iron'), True)).to_be(26)
    expect(withdraw_set(steel, True)).to_equal([('Iron ore', 8), ('Coal', 16)])
    bot = Superheater()
    bot.use_fire_runes = True
    bot.recipe = steel
    scene.item(561, 'Nature rune', 10)
    scene.item(554, 'Fire rune', 3)
    scene.item(440, 'Iron ore')
    scene.item(453, 'Coal', 2)
    expect(bot.can_smelt_one()).to_be(False)
    scene.pack[1].count = 4
    expect(bot.can_smelt_one()).to_be(True)
    spy_on(event_signal, 'pending', returns=False)
    expect(EnsureGear(bot).validate()).to_be(False)
    alcher = Alcher()
    alcher.fires_per_cast = 5
    expect(AlchGear(alcher).validate()).to_be(False)


test('bank magic uses preferred staves or exact fuel and whole funded recipe quantities', magic_funding)


def course_progress():
    from rs2004.agility_course import advance_course, resync_course
    scene = Scene()
    bot = Fake(step=0, laps=0, log=scene.log, current_name=lambda: 'log')
    advance_course(bot, ['log', 'net'])
    expect(bot.step).to_be(1)
    expect(bot.laps).to_be(0)
    advance_course(bot, ['log', 'net'])
    expect(bot.step).to_be(0)
    expect(bot.laps).to_be(1)
    expect(resync_course(bot, ['log', 'net'], 'net', 'course')).to_be(True)
    expect(bot.step).to_be(1)
    expect(resync_course(bot, ['log', 'net'], 'missing', 'course')).to_be(False)
    expect(bot.step).to_be(1)
    expect(arena.training_hop(12, 60) is not None).to_be(True)
    expect(arena.training_hop(-1, 1)).to_be(None)
    expect(arena.obstacle_outcome(6, 5, 6, False)).to_be('arrived')
    expect(arena.obstacle_outcome(5, 5, 6, True)).to_be('fallen')


test('shared lap progress preserves resync and counts only the course boundary; training hops find traps', course_progress)


def unread_strings():
    reads = 0
    for n in range(5):
        action = fletcher.stock_action('unready', False, True)
        expect(action).to_be('retry-unready')
        reads = fletcher.next_empty_reads(reads, action)
    expect(reads).to_be(0)
    for n in range(3):
        reads = fletcher.next_empty_reads(reads, fletcher.stock_action('ready', False, False))
    expect(reads).to_be(3)
    expect(fletcher.next_empty_reads(reads, 'ok')).to_be(0)


test('an unread empty bank never counts toward Fletcher depletion even after its wait times out', unread_strings)


def gem_refusal():
    from bots import gem_cutter as gems
    scene = Scene(Tile(3200, 3200, 0))
    scene.item(1755, 'Chisel')
    marked = []
    finished = []
    bot = gems.GemCutter()
    bot.settings = SettingsBag({'gems': ['Sapphire'], 'fast_bank': False})
    spy_on(bot, 'log', impl=scene.log)
    spy_on(bot, 'request_finish', impl=lambda reason: finished.append(reason))
    bot.on_start()
    spy_on(bot, 'mark_empty', impl=lambda gem: marked.append(gem.key))
    spy_on(gems, 'nearest_bank', returns={'name': 'test', 'tile': {'x': 3200, 'z': 3200, 'level': 0}})
    spy_on(gems, 'open_bank_access', impl=answer(True))
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'ready', returns=True)
    spy_on(bank, 'deposit_all_matching', impl=answer(True))
    spy_on(bank, 'count_by_id', returns=10)
    spy_on(bank, 'withdraw_x_by_id', impl=answer(False))
    spy_on(bank, 'close', impl=answer(True))
    run_wait(gems.BankTrip(bot).execute())
    expect(marked).to_equal([])
    expect(finished).to_equal([])
    spy_on(bank, 'count_by_id', returns=0)
    run_wait(gems.BankTrip(bot).execute())
    run_wait(gems.BankTrip(bot).execute())
    expect(marked).to_equal([])
    run_wait(gems.BankTrip(bot).execute())
    expect(marked).to_equal(['sapphire'])


test('GemCutter retries a refused stocked withdrawal and marks only a confirmed missing gem', gem_refusal)


def solo_bank_readiness():
    scene = Scene(Tile(2655, 3283, 0))
    for n in range(28):
        scene.item(1436, 'Rune essence')
    finished = []
    bot = Fake(mode='Solo', conf=rc.RUNES['Nature runes'], stay_in_altar=False, coins_target=3000,
               ess_per=0, walk_to=answer(True), log=scene.log, request_finish=lambda reason: finished.append(reason))
    spy_on(rc, 'open_route_bank', impl=answer(True))
    spy_on(bank, 'set_note_mode', impl=answer(True))
    deposited = []
    def deposit(predicate):
        for item in list(scene.pack):
            if predicate(item.name, item.id):
                deposited.append(item.id)
                scene.pack.remove(item)
        return True
        yield
    spy_on(bank, 'deposit_all_matching', impl=deposit)
    spy_on(bank, 'wait_ready', impl=answer(False))
    task = rc.BankRestock(bot)
    run_wait(task.execute())
    expect(len(deposited)).to_be(28)
    expect(inventory.free()).to_be(28)
    expect(task.empty_reads).to_be(0)
    expect(finished).to_equal([])
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'count', returns=0)
    run_wait(task.execute())
    expect(finished).to_equal(['JiveRC: missing Nature talisman in inventory and bank'])


test('solo frees a full essence pack for its talisman and never interprets an unread bank as depletion', solo_bank_readiness)


def short_fuel():
    from bots.superheater import Superheater, Restock, recipe_for_bar
    scene = Scene()
    bot = Superheater()
    bot.recipe = recipe_for_bar('Steel')
    bot.natures = 50
    bot.bind_log(scene.log)
    finished = []
    bot.bind_finish(lambda reason: finished.append(reason))
    scene.item(561, 'Nature rune', 2)
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'count', returns=0)
    expect(run_wait(Restock(bot).top_up_natures())).to_be(True)
    expect(finished).to_equal([])
    scene.pack = []
    expect(run_wait(Restock(bot).top_up_natures())).to_be(False)
    expect(finished).to_equal(['no Nature runes in the bank'])


test('Superheater consumes its last funded casts when the bank cannot top up to a full trip', short_fuel)


def depot_empty_batch():
    from bots.depot import tasks
    from bots.depot.logic import line_key
    scene = Scene()
    line = Fake(id=-1, name='Logs', quantity=10)
    unavailable = set()
    advanced = []
    bot = Fake(current_batch=lambda: Fake(lines=[line]), current_client=lambda: 'runner', held=lambda line: 0,
               shortfall=lambda: [] if len(unavailable) > 0 else [line], unavailable=unavailable,
               log=scene.log, advance_batch=lambda: advanced.append(True))
    spy_on(tasks, 'live_catalog', returns=Fake(by_id={}))
    spy_on(bank, 'items', returns=[])
    spy_on(bank, 'deposit_all_matching', impl=answer(True))
    spy_on(bank, 'set_note_mode', impl=answer(True))
    task = tasks.DepotBank(bot)
    for n in range(2):
        run_wait(task.supply())
    expect(advanced).to_equal([])
    run_wait(task.supply())
    expect(advanced).to_equal([True])
    expect(line_key(line) in unavailable).to_be(True)


test('the existing depot queue advances after confirmed unsupplyable empty batches', depot_empty_batch)


def smith_depleted_without_tool():
    scene = Scene()
    scene.item(1339, 'Steel warhammer')
    bot = smith.SmithingBot()
    bot.bar = 'Steel'
    bot.product = 'Chainbody'
    bot.bank_stand = Tile(3185, 3440, 0)
    bot.booth_name = 'Bank booth'
    bot.trips = 0
    bot.bind_log(scene.log)
    finished = []
    bot.bind_finish(lambda reason: finished.append(reason))
    spy_on(smith, 'walk_opening', impl=answer(True))
    spy_on(bank, 'open_booth', impl=answer(True))
    spy_on(bank, 'wait_ready', impl=answer(True))
    spy_on(bank, 'items', returns=[Fake(id=2353, name='Steel bar', count=2)])
    predicates = []
    def deposit(predicate):
        predicates.append(predicate('Steel warhammer', 1339))
        scene.pack = []
        return True
        yield
    spy_on(bank, 'deposit_all_matching', impl=deposit)
    withdrawal = spy_on(bank, 'withdraw_by_id', returns=False)
    run_wait(smith.BankTrip(bot).execute())
    expect(predicates).to_equal([True])
    expect(finished).to_equal(['SmithingBot: fewer than 3 Steel bar left'])
    expect(withdrawal.called()).to_be(False)


test('Smithing deposits a warhammer and finishes depleted bars before attempting to acquire a missing tool', smith_depleted_without_tool)

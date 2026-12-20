"""P4 style, shared action, potion and opponent outcomes."""

import _core
from bots.auto_fighter import AutoFighter
from rs2004 import combat_tasks as actions
from rs2004.bank import bank, configured_loot_names
from rs2004.catalogs.combat import SUPER_SET, PotionPlan
from rs2004.combat_potions import FighterPotions, fighter_potion_plans
from rs2004.game import game, skills
from rs2004.settings import SettingsBag
from rs2004.tabs import minimum_melee_style, dragon_melee_style, resolve_combat_style, describe_combat_style


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def styles():
    expect(minimum_melee_style(10, 10, 10)).to_be('attack')
    expect(minimum_melee_style(11, 10, 10)).to_be('strength')
    expect(minimum_melee_style(11, 12, 10)).to_be('defence')
    offered = [(0, '(Accurate)'), (1, '(Aggressive)'), (2, '(Defensive)')]
    levels = {'attack': 20, 'strength': 21, 'defence': 22}
    expect(resolve_combat_style('minimum', offered, levels).effective).to_be('attack')
    levels['attack'] = 23
    expect(resolve_combat_style('minimum', offered, levels).effective).to_be('strength')
    spear = [(0, '(Controlled)'), (3, '(Defensive)')]
    result = resolve_combat_style('minimum', spear, levels)
    expect(result.mode).to_be(0)
    expect(describe_combat_style(result)).to_be('minimum → controlled (training Attack, Strength & Defence)')
    expect(resolve_combat_style('strength', spear).effective).to_be('defence')
    expect(resolve_combat_style('minimum', [(1, '(Defensive)')], levels).mode).to_be(1)
    expect(resolve_combat_style('minimum', [], levels)).to_be(None)
    spy_on(_core, 'get_max_stat', impl=lambda index: {0: 30, 2: 25, 1: 26}[index])
    expect(resolve_combat_style('minimum', offered).effective).to_be('strength')
    expect(dragon_melee_style('minimum', ' Dragon longsword ', ['Blue dragon'])).to_be('controlled')
    expect(dragon_melee_style('attack', 'Dragon longsword', ['Blue dragon', 'Black demon'])).to_be('attack')
    expect(dragon_melee_style('attack', 'Dragon longsword', ['Blue dragon', 'Black demon'], 'Black dragon')).to_be('controlled')
    expect(dragon_melee_style('minimum', None, [])).to_be('minimum')
    expect(configured_loot_names([' Rune platelegs ', '', 'RUNE PLATELEGS'])).to_equal(['rune platelegs', 'rune plateskirt'])


test('minimum rechecks levels, breaks ties and uses spear fallback; dragon style follows the actual target', styles)


def autocast_retry():
    scene = Scene(Tile(3200, 3200, 0))
    spy_on(event_signal, 'pending', returns=False)
    spy_on(actions.autocast, 'armed', returns=False)
    spy_on(actions.autocast, 'staff_tab_attached', returns=False)
    bot = Fake(spell='Wind strike', casts_left=lambda: 20, set_status=scene.log, log=scene.log, weapon='Staff of air')
    task = actions.ArmAutocast(bot)
    expect(task.validate()).to_be(False)
    scene.wear('Staff of air')
    expect(task.validate()).to_be(True)
    spy_on(actions.autocast, 'arm', impl=answer(False))
    for n in range(5):
        run_wait(task.execute())
    expect(task.validate()).to_be(False)
    expect(scene.logged('retrying in 60s')).to_be(True)
    scene.clock += 60000
    expect(task.validate()).to_be(True)
    spy_on(actions.autocast, 'arm', impl=answer(True))
    run_wait(task.execute())
    expect(task.fails).to_be(0)
    task.enabled = lambda: False
    expect(task.validate()).to_be(False)
    spy_on(event_signal, 'pending', returns=True)
    run_wait(task.execute())


test('a wielded staff admits delayed attachment, failures back off and interruption sends no action', autocast_retry)


def last_bite():
    scene = Scene(Tile(3200, 3200, 0))
    spy_on(event_signal, 'pending', returns=False)
    scene.stats['hitpoints'] = 10
    food = scene.item(333, 'Trout', actions=['Eat'], effect=lambda op: scene.take(333))
    bot = Fake(set_status=scene.log)
    expect(run_wait(actions.eat_selected_food(bot, food))).to_be(True)
    expect(scene.has(333)).to_be(False)
    expect(run_wait(actions.eat_selected_food(bot, None))).to_be(False)
    food = scene.item(333, 'Trout', actions=['Eat'], effect=lambda op: False)
    expect(run_wait(actions.eat_selected_food(bot, food))).to_be(False)
    expect(run_wait(actions.eat_selected_food(bot, food, 'heal'))).to_be(False)
    spy_on(skills, 'level', returns=20)
    expect(actions.should_eat_now('Trout', 1)).to_be(True)
    expect(actions.should_eat_now('Trout', 0)).to_be(False)
    stub(food, interact=lambda op: True)
    scene.later(lambda: scene.stats.update({'hitpoints': 17}))
    expect(run_wait(actions.eat_selected_food(bot, food, 'heal'))).to_be(True)


test('a consumed last bite confirms despite net damage, while refusal and no food stay false', last_bite)


def potion_sips(mode):
    def check():
        scenario_mode = mode
        scene = Scene(Tile(3200, 3200, 0))
        spy_on(event_signal, 'pending', returns=False)
        spy_on(bank, 'is_open', returns=False)
        effective = {'attack': 50}
        spy_on(skills, 'level', returns=50)
        spy_on(skills, 'effective', impl=lambda skill: effective.get(skill, 50))
        plan = PotionPlan(SUPER_SET[0], 'Super attack(3)', 2)
        potions = FighterPotions([plan], scene.log)
        def drink(op):
            if scenario_mode == 'refused':
                return False
            if scenario_mode == 'exception':
                raise RuntimeError('drink failed')
            if scenario_mode == 'interrupt':
                spy_on(event_signal, 'pending', returns=True)
                return True
            if scenario_mode == 'success':
                scene.take(2436)
                scene.item(145, 'Super attack(3)', actions=['Drink'])
                effective['attack'] = 62
            return True
        scene.item(2436, 'Super attack(4)', actions=['Drink'], effect=drink)
        expect(potions.keep_names()).to_equal(SUPER_SET[0].doses)
        expect(potions.held(plan)).to_be(1)
        if mode == 'exception':
            caught = False
            try:
                run_wait(potions.sip())
            except RuntimeError:
                caught = True
            expect(caught).to_be(True)
        else:
            expect(run_wait(potions.sip())).to_be(mode == 'success')
        expect(potions.busy).to_be(False)
        expect(potions.due()).to_be(None)
        expect(potions.retry_at > scene.ticks).to_be(True)
    return check


for mode in ['success', 'refused', 'interrupt', 'timeout', 'exception']:
    test('potion acknowledgement and busy/cooldown cleanup: ' + mode, potion_sips(mode))


def potion_restock():
    scene = Scene(Tile(3200, 3200, 0))
    spy_on(event_signal, 'pending', returns=False)
    spy_on(bank, 'set_note_mode', impl=answer(True))
    stock = {'Super attack(1)': 3}
    spy_on(bank, 'count', impl=lambda name: stock.get(name, 0))
    calls = []
    def withdraw(name, qty):
        calls.append((name, qty))
        scene.item(149, name, qty, actions=['Drink'])
        stock[name] -= qty
        return True
        yield
    spy_on(bank, 'withdraw_x', impl=withdraw)
    plans = fighter_potion_plans(SettingsBag({'use_super_attack': True, 'super_attack_count': 3, 'use_super_strength': True}), 'melee', [])
    potions = FighterPotions(plans, scene.log)
    run_wait(potions.restock(26))
    expect(calls).to_equal([('Super attack(1)', 2)])
    expect(potions.held(plans[0])).to_be(2)
    expect(scene.logged('continuing unboosted')).to_be(True)
    expect(len(fighter_potion_plans(SettingsBag({'use_super_attack': True, 'use_super_defence': True}), 'mage', []))).to_be(1)
    expect(fighter_potion_plans(SettingsBag({'use_super_attack': True, 'super_attack_count': 0}), 'melee', [])).to_equal([])
    run_wait(FighterPotions([], scene.log).restock())


test('potions restock partial doses within reserved food/escape slots and warn once for missing stock', potion_restock)


def identity():
    scene = Scene(Tile(3200, 3200, 0))
    spy_on(event_signal, 'pending', returns=False)
    spy_on(npcs, 'all', impl=lambda: scene.npcs)
    spy_on(game, 'attacked_by_player', returns=False)
    bot = AutoFighter()
    bot.died = False
    bot.kills = 0
    target = scene.npc('Guard', ['Attack'], id=9)
    stub(target, health=0, max_health=20)
    bot.opponent = (target.index, target.id)
    bot.observe_opponent()
    bot.observe_opponent()
    expect(bot.kills).to_be(1)
    scene.fighting = True
    expect(bot.combat_active()).to_be(False)
    bot.opponent = (target.index, target.id)
    stub(target, id=10, health=20)
    bot.observe_opponent()
    expect(bot.kills).to_be(1)
    expect(bot.opponent).to_be(None)
    bot.opponent = (target.index, target.id)
    stub(target, targets_another_player=lambda: True)
    bot.observe_opponent()
    expect(bot.kills).to_be(1)
    expect(bot.opponent).to_be(None)
    bot.opponent = (target.index, target.id)
    bot.died = True
    bot.observe_opponent()
    expect(bot.kills).to_be(1)
    expect(bot.opponent).to_be(None)


test('confirmed NPC death counts once, slot reuse/disappearance and player death do not count as kills', identity)


def potion_unavailable():
    scene = Scene(Tile(3200, 3200, 0))
    spy_on(event_signal, 'pending', returns=False)
    spy_on(bank, 'is_open', returns=False)
    plan = PotionPlan(SUPER_SET[0], 'Super attack(3)', 1)
    potions = FighterPotions([plan], scene.log)
    expect(run_wait(potions.sip())).to_be(False)
    scene.item(149, 'Super attack(1)', actions=[])
    expect(run_wait(potions.sip())).to_be(False)
    expect(potions.busy).to_be(False)
    spy_on(bank, 'set_note_mode', impl=answer(False))
    run_wait(potions.restock())
    spy_on(bank, 'set_note_mode', impl=answer(True))
    spy_on(bank, 'count', returns=10)
    spy_on(bank, 'withdraw_x', impl=answer(False))
    scene.pack = []
    run_wait(potions.restock())
    expect(potions.held(plan)).to_be(0)
    spy_on(event_signal, 'pending', returns=True)
    run_wait(potions.restock())


test('missing Drink action, absent potion, refused bank mode and failed withdrawal do not claim supply', potion_unavailable)


def giant_attacker_priority(safespot, held):
    def check():
        import bots.fire_giant as giants
        scene = Scene(Tile(2575, 9893, 0))
        state = {'pending': False}
        spy_on(event_signal, 'pending', impl=lambda: state['pending'])
        chosen = []
        def attacked(op):
            chosen.append('attacker')
            state['pending'] = True
            return True
        nearer = scene.npc('Fire giant', ['Attack'], tile=Tile(2576, 9893, 0), dist=1)
        attacker = scene.npc('Fire giant', ['Attack'], tile=Tile(2577, 9893, 0), dist=2, targets_me=True, effect=attacked)
        stub(nearer, health=100)
        stub(attacker, health=100)
        use_spot = safespot
        bot = Fake(status='', died=False, panic_hp=0.25, need_eat=lambda: False, check_retreat=lambda: False,
                   field_giants=lambda: scene.npcs, uses_safespot=lambda: use_spot, at_safespot=lambda: True,
                   in_attack_range=lambda target: True, use_special=False, ammo='Iron arrow',
                   find_loot=lambda: None, needs_resupply=lambda: False, bury_bones=False, retreated=False, style='range', weapon='Maple shortbow',
                   log=scene.log, target_idx=None, engaged_idx=None, kills=0)
        fight = giants.Fight(bot)
        if held:
            fight.target_idx = nearer.index
            fight.engaged_at = giants.now_ms() - giants.RE_ENGAGE_MS - 1
            fight.engaged_health = nearer.health
        run_wait(fight.execute())
        expect(chosen).to_equal(['attacker'])
        expect(bot.engaged_idx).to_be(attacker.index)
        expect(bot.kills).to_be(0)
    return check


for safespot, held in [(False, False), (False, True), (True, False), (True, True)]:
    test('FireGiant prefers the actual attacker at selection or a stalled re-pick: ' + str((safespot, held)), giant_attacker_priority(safespot, held))


def optional_departure():
    from rs2004 import bank_teleport
    scene = Scene(Tile(3000, 3300, 0))
    bot = AutoFighter()
    bot.anchor = Tile(3209, 3379, 0)
    bot.style = 'mage'
    bot.spell = 'Wind Strike'
    bot.runes_withdraw = 10
    closes = []
    departures = []
    def close():
        closes.append(True)
        return True
        yield
    def depart(to, keep, log=None):
        departures.append((to, keep))
        return True
        yield
    spy_on(bank, 'close', impl=close)
    spy_on(bank_teleport, 'depart', impl=depart)
    expect(run_wait(bot.depart_bank(scene.log))).to_be(True)
    expect(closes).to_equal([True])
    expect(departures).to_equal([])
    bot.bank_teleport = 'Varrock'
    expect(run_wait(bot.depart_bank(scene.log))).to_be(True)
    expect(departures[0][0]).to_equal(bot.anchor)
    expect(len(departures[0][1]) > 0).to_be(True)


test('bank teleport Off keeps normal departure; opt-in sends the combat rune reserve to the planner', optional_departure)


def firegiant_last_bite():
    from bots.fire_giant import FireGiant
    scene = Scene(Tile(2575, 9893, 0))
    spy_on(event_signal, 'pending', returns=False)
    scene.item(379, 'Lobster', actions=['Eat'], effect=lambda op: scene.take(379))
    bot = FireGiant()
    bot.food_name = 'Lobster'
    expect(run_wait(bot.eat_once())).to_be(True)
    expect(bot.food_count()).to_be(0)
    expect('eating Lobster' in bot.status).to_be(True)
    bot.spell = 'Wind strike'
    spy_on(actions.autocast, 'arm', impl=answer(True))
    run_wait(actions.ArmAutocast(bot).execute())
    expect(bot.status).to_be('arming autocast: Wind strike')


test('FireGiant host supports shared last-bite and arming status without a set_status method', firegiant_last_bite)


def arena_return_budget(enabled):
    def check():
        import bots.brimhaven_agility as arena
        scene = Scene(Tile(2655, 3283, 0))
        can_spell = enabled
        scene.item(995, 'Coins', 1000)
        for n in range(25):
            scene.item(379, 'Lobster')
        spy_on(arena.bank_teleport, 'cast', impl=answer(False))
        spy_on(arena.bank_teleport, 'unlocked', returns=can_spell)
        def stock(name):
            if can_spell:
                scene.item(563, 'Law rune', 2)
                scene.item(555, 'Water rune', 2)
            return can_spell
            yield
        spy_on(arena.bank_teleport, 'stock', impl=stock)
        spy_on(bank, 'open_nearest', impl=answer(True))
        spy_on(bank, 'close', impl=answer(True))
        def deposit(predicate):
            scene.pack = [i for i in scene.pack if not predicate(i.name, i.id)]
            return True
            yield
        def withdraw(name, count):
            for n in range(count):
                scene.item(379, name)
            return True
            yield
        spy_on(bank, 'deposit_all_matching', impl=deposit)
        spy_on(bank, 'withdraw_x', impl=withdraw)
        bot = Fake(status='', food_name='Lobster', in_arena_now=lambda: False, paid=lambda: False,
                   coin_count=lambda: inventory.count('Coins'), food_in_pack=lambda: inventory.count('Lobster'),
                   food_per_trip=25, steal_restock=False, log=scene.log, ticket_count=lambda: 0, bank_at_tickets=1000)
        run_wait(arena.BankTrip(bot).execute())
        expect(inventory.count('Lobster')).to_be(24 if can_spell else 25)
        expect(inventory.free() >= 1).to_be(True)
    return check


test('Ardougne return runes reserve a ticket slot alongside food and coins', arena_return_budget(True))
test('locked Ardougne return retains the normal food budget', arena_return_budget(False))


def unprepared_camp():
    from bots.auto_fighter import BankRun, ReturnToAnchor
    scene = Scene(Tile(3183, 3436, 0))
    spy_on(event_signal, 'pending', returns=False)
    bot = AutoFighter()
    bot.died = False
    bot.style = 'mage'
    bot.spell = 'Wind Strike'
    bot.runes_withdraw = 100
    bot.ammo_restock_below = 0.25
    bot.food = 'Trout'
    bot.food_withdraw = 10
    bot.bank_food_empty = False
    bot.supply_empty = False
    bot.bank_after_solve = False
    bot.auto_bank = False
    bot.anchor = Tile(3209, 3379, 0)
    bot.leash = 12
    spy_on(bot, 'due_for_timed_bank', returns=False)
    expect(ReturnToAnchor(bot).validate()).to_be(False)
    expect(BankRun(bot).validate()).to_be(True)
    scene.item(333, 'Trout')
    scene.item(556, 'Air rune', 100)
    scene.item(558, 'Mind rune', 100)
    expect(ReturnToAnchor(bot).validate()).to_be(True)


test('missing food or cast supplies selects banking before distant camp travel', unprepared_camp)


def resume_after_food():
    from bots.auto_fighter import Fight
    from rs2004.reach import reach
    scene = Scene(Tile(3209, 3379, 0))
    scene.fighting = True
    spy_on(event_signal, 'pending', returns=False)
    spy_on(npcs, 'all', impl=lambda: scene.npcs)
    spy_on(game, 'set_combat_style', returns=True)
    spy_on(reach, 'entity_op', impl=answer('done'))
    target = scene.npc('Guard', ['Attack'], id=9, targets_me=True)
    stub(target, health=20, max_health=22)
    bot = AutoFighter()
    bot.style = 'melee'
    bot.melee_style = 'minimum'
    bot.target = 'Guard'
    bot.anchor = scene.at
    bot.leash = 12
    bot.died = False
    bot.panic_at = 0.25
    bot.resume_attack = False
    spy_on(bot, 'need_eat', returns=True)
    spy_on(bot, 'combat_stalled', returns=False)
    fight = Fight(bot)
    spy_on(fight, '_find_target', returns=target)
    run_wait(fight.execute())
    expect(bot.resume_attack).to_be(True)
    expect(bot.opponent).to_equal((target.index, target.id))
    spy_on(bot, 'need_eat', returns=False)
    expect(fight.validate()).to_be(True)
    bot.resume_attack = False
    expect(fight.validate()).to_be(False)


test('food interruption keeps opponent identity and permits reacquisition despite stale combat state', resume_after_food)


def giant_depletion():
    from bots.fire_giant import FireGiant, Fight
    from bots.firegiant.logic import must_resupply
    scene = Scene(Tile(2575, 9893, 0))
    spy_on(event_signal, 'pending', returns=False)
    bot = FireGiant()
    bot.style = 'melee'
    bot.food_name = 'Lobster'
    bot.bank_empty = False
    bot.supply_empty = False
    bot.died = False
    expect(bot.needs_resupply()).to_be(True)
    run_wait(Fight(bot).execute())
    expect(run_wait(Fight(bot)._leash(1))).to_be(True)
    expect(must_resupply(False, True, False, False)).to_be(False)
    expect(must_resupply(True, False, True, False)).to_be(True)
    expect(must_resupply(True, False, True, True)).to_be(False)


test('FireGiant yields fight and leash immediately on depletion while retaining known-empty-bank policy', giant_depletion)


def hold_flickering_target():
    import bots.fire_giant as giants
    scene = Scene(Tile(2575, 9893, 0))
    state = {'pending': False}
    spy_on(event_signal, 'pending', impl=lambda: state['pending'])
    clicked = []
    held = scene.npc('Fire giant', ['Attack'], effect=lambda op: clicked.append('held'))
    other = scene.npc('Fire giant', ['Attack'], targets_me=True, effect=lambda op: clicked.append('other'))
    stub(held, health=100)
    stub(other, health=100)
    bot = Fake(status='', died=False, panic_hp=0.25, need_eat=lambda: False, needs_resupply=lambda: False,
               check_retreat=lambda: False, field_giants=lambda: scene.npcs, uses_safespot=lambda: False,
               find_loot=lambda: None, bury_bones=False, retreated=False, log=scene.log, kills=0)
    fight = giants.Fight(bot)
    fight.target_idx = held.index
    fight.engaged_at = giants.now_ms()
    fight.engaged_health = 100
    scene.later(lambda: state.update({'pending': True}))
    run_wait(fight.execute())
    expect(fight.target_idx).to_be(held.index)
    expect(clicked).to_equal([])


test('a healthy held giant is retained through transient facing flags until the stall policy permits a re-pick', hold_flickering_target)

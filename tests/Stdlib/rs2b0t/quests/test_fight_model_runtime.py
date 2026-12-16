"""Combat planning must preserve resources and distinguish a bad race from a safe opening."""

from rs2004.catalogs.record import Record
from rs2004.quests.fight import chain, decide, leave, melee, model, race


def fighter():
    return Record({'attack': 75, 'strength': 75, 'defence': 75, 'magic': 70, 'ranged': 70})


def models():
    foe = melee.foe_by_npc(1)
    p = fighter()
    parts = spy_on(model, 'foe_attack_parts', returns=Record({'melee': 1, 'zap': 0}))
    phase = Record({'name': 'spell', 'per_action': 2, 'action_ticks': 1, 'actions': 1})
    base = {'foe': foe, 'fighter': p, 'hp': 20, 'max_hp': 50, 'foe_hp': 10, 'phases': [phase],
            'bites': [12, 12], 'eat_line': 20, 'max_ticks': 20}
    res = model.simulate_fight(Record(base))
    expect(res.bites_used).to_be(2)
    expect(res.how).to_be('has nothing left to attack with')
    expect(base['bites']).to_equal([12, 12])
    base['phases'] = [Record({'per_action': 0, 'action_ticks': 1, 'actions': 0})]
    base['bites'] = []
    base['prayer'] = Record({'points': 0, 'level': 43, 'doses': 1})
    res = model.simulate_fight(Record(base))
    expect(res.prayer_left.doses).to_be(0)
    expect(res.prayer_left.points < model.prayer_dose_points(43)).to_be(True)
    expect(base['prayer'].doses).to_be(1)
    expect(res.how).to_be('runs out of time')
    base['prayer'] = None
    base['hp'] = 1
    parts.mock_return_value(Record({'melee': 20, 'zap': 0}))
    expect(model.simulate_fight(Record(base)).how).to_be('dies')
    spy_on(model, 'foe_peak_hit', returns=10)
    for won, hp, used, bites, safe in [[False, 20, 0, 2, False], [True, 2, 0, 2, False],
                                      [True, 20, 0, 0, False], [True, 20, 2, 2, False], [True, 20, 0, 2, True]]:
        judged = model.judge_fight(Record({'won': won, 'min_hp': hp, 'ticks': 5, 'how': 'dies', 'bites_used': used}), foe, bites)
        expect(judged.ok).to_be(safe)
    expect(model.pick_bite([], 1, 50)).to_be(-1)
    expect(model.pick_bite([12], 20, 50)).to_be(0)
    expect(model.foe_eat_line(0, 10, 50)).to_be(0)
    expect(model.fight_start_hp(0, 10)).to_be(0)


test('the model consumes finite phases, bites and prayer independently and judges a reserve for the walk out', models)


def food_and_spells():
    expect(model.bites_in('Cake')).to_be(3)
    expect(model.bites_in('Lobster')).to_be(1)
    bites = model.food_bites({'cake': 1, 'lobster': 2}, ['Cake', 'Cake', 'Lobster'])
    expect(bites).to_equal([4, 4, 4, 12, 12])
    expect(model.food_pool_heal({'lobster': 2}, ['Lobster'])).to_be(24)
    stock = {'air rune': 3, 'mind rune': 3}
    choose = lambda magic, count, worn: 'Wind Strike' if count('Mind rune') > 0 else None
    phases = model.cast_plan(stock, [], 1, choose, 10)
    expect(len(phases)).to_be(1)
    expect(phases[0].actions).to_be(3)
    expect(stock['mind rune']).to_be(3)
    expect(model.spells_of(phases)).to_be('3 Wind Strike')
    expect(model.spells_of([Record({'name': 'melee'})])).to_be('no spell')
    foe = melee.foe_by_npc(1)
    p = fighter()
    expect(model.melee_phase(Record({'attack': 0, 'strength': 1}), foe)).to_be_null()
    exchange = spy_on(model, 'melee_exchange', returns=Record({'our_per_swing': 0}))
    expect(model.melee_phase(p, foe)).to_be_null()
    exchange.mock_return_value(Record({'our_per_swing': 20}))
    expect(model.melee_odds(foe, p, 50, 50, 1, [12, 12]).ok).to_be(True)
    expect(model.melee_odds(foe, p, 50, 50, 1, []).ok).to_be(False)
    p.attack = 0
    expect(model.melee_odds(foe, p, 50, 50, 1, [12]).ok).to_be(False)


test('food and spell phases count partial consumables without spending the snapshot', food_and_spells)


def reading(**changes):
    fields = {'hp': 80, 'max_hp': 100, 'food': 5, 'eat_line': 25, 'eats_since_progress': 0,
              'since_click_ms': 2000, 'ate_since_click': False, 'target_in_combat': True,
              'unhit_ms': 0, 'stuck_ms': 0, 'swung': False, 'hit_by_other': False, 'can_retarget': False,
              'unreachable_ms': 0, 'scripted': False, 'rate': 0, 'priced': 0,
              'race': Record({'elapsed_ms': 0, 'taken': 0, 'foe_total': 100, 'foe_health': 100,
                              'hp': 80, 'food_heal': 60, 'peak_hit': 10})}
    for key, value in changes.items():
        fields[key] = value
    return Record(fields)


def fight_decisions():
    expect(decide.start_gate(10, 100, 1, 5)).to_be('eat')
    expect(decide.health_fell(Record({'health': 10, 'total': 10}), Record({'health': 0, 'total': 0}))).to_be(False)
    cases = [
        [{'hp': 20, 'food': 1}, 'leave', 'eat line'],
        [{'eats_since_progress': 6}, 'leave', '6 times'],
        [{'hit_by_other': True, 'unhit_ms': 6000, 'can_retarget': True}, 'retarget', 'another npc'],
        [{'hit_by_other': True, 'unhit_ms': 90000}, 'drop', 'another npc'],
        [{'hit_by_other': True, 'stuck_ms': 15000, 'can_retarget': True}, 'retarget', 'bar has not moved'],
        [{'unhit_ms': 6000, 'unreachable_ms': 6000}, 'drop', 'no route'],
        [{'unhit_ms': 90000, 'swung': True}, 'drop', 'attack is refused'],
        [{'unhit_ms': 90000}, 'drop', 'weapon or ammunition'],
        [{'stuck_ms': 120000}, 'drop', 'health has not gone down'],
        [{'rate': 200, 'priced': 20}, 'leave', 'price of 20'],
        [{'rate': 200}, 'leave', 'no price'],
        [{'ate_since_click': True}, 'attack', 'eating cleared'],
        [{'target_in_combat': False, 'since_click_ms': 3000}, 'attack', 'no hit'],
        [{'since_click_ms': 8000}, 'attack', 'due again'],
    ]
    for changes, action, reason in cases:
        result = decide.decide_fight(reading(**changes))
        expect(result.action).to_be(action)
        expect(reason in result.why).to_be(True)
    expect(decide.decide_fight(reading(), lambda r: 'no food source').why).to_be('no food source')
    spy_on(decide, 'race_lost', returns=Record({'lost': True, 'why': 'losing race'}))
    for values in [{'hit_by_other': True, 'unhit_ms': 100}, {'hit_by_other': True, 'stuck_ms': 100}]:
        expect(decide.decide_fight(reading(**values)).action).to_be('drop')
    expect(decide.decide_fight(reading(rate=10, hp=30, food=2)).why).to_be('losing race')


test('combat decisions retreat before attacking and distinguish stalled, unreachable and contested targets', fight_decisions)


def observed_race():
    watch = decide.FightWatch(10, 1)
    view = Record({'hp': 100, 'max_hp': 100, 'food': 5, 'food_heal': 60, 'swung': False,
                   'health': 0, 'total': 0, 'in_combat': False, 'unreachable': False, 'other_attacker': True, 'npc_id': 1})
    watch.observe(0, view)
    watch.clicked(1)
    view.hp = 90
    view.food = 4
    view.swung = True
    view.unreachable = True
    observed = watch.observe(3000, view)
    expect(observed.eats_since_progress).to_be(1)
    expect(observed.ate_since_click).to_be(True)
    view.total = 100
    view.health = 90
    observed = watch.observe(6000, view)
    expect(observed.eats_since_progress).to_be(0)
    expect(observed.unreachable_ms).to_be(3000)
    r = race.FightRace()
    expect(r.elapsed_ms(1)).to_be(0)
    r.observe(0, 0)
    r.observe(1, 100)
    r.observe(2, 80)
    expect(r.taken()).to_be(20)
    base = {'elapsed_ms': 60000, 'taken': 40, 'peak_hit': 10, 'hp': 30, 'food_heal': 0, 'foe_total': 100, 'foe_health': 100}
    expect(race.race_lost(Record(base)).lost).to_be(True)
    base['foe_health'] = 90
    expect(race.race_lost(Record(base)).lost).to_be(True)
    base['taken'] = 10
    base['elapsed_ms'] = 20000
    base['hp'] = 100
    base['foe_health'] = 99
    expect(race.race_lost(Record(base)).lost).to_be(False)
    base['foe_health'] = 1
    expect(race.race_lost(Record(base)).lost).to_be(False)
    foe = melee.foe_by_npc(1)
    p = fighter()
    for protection in [None, 'melee', 'magic', 'missiles']:
        expect(leave.priced_loss_per_minute(foe, p, protection) >= 0).to_be(True)
    expect(leave.threatened(1, 0, 0, 4)).to_be(True)


test('combat observations track eaten food, health loss, target progress and conservative race estimates', observed_race)


def mixed_attacks_and_chains():
    foe = melee.foe_by_npc(1)
    p = fighter()
    expect(melee.roll_hit(0, 50)).to_be(0)
    for lands in [0.5, 'sure', 'ranged', 'magic']:
        foe.zap = Record({'max': 10, 'share': 0.5, 'lands': lands})
        expect(melee.foe_zap_hit(foe, p) > 0).to_be(True)
        parts = melee.foe_attack_parts(foe, p)
        expect(parts.zap > 0).to_be(True)
        for protect in ['magic', 'missiles']:
            expect(leave.priced_loss_per_minute(foe, p, protect) >= 0).to_be(True)
    expect(melee.our_hit_chance(p, foe) > 0).to_be(True)
    p.strength = -100
    expect(melee.melee_exchange(p, foe).kill_ticks).to_be(float('inf'))
    expect(chain.fight_chain([], fighter(), 50, 50, []).judged).to_be(False)
    expect(chain.fight_chain([foe], Record({'attack': 0}), 50, 50, []).judged).to_be(False)
    foe.zap = None
    expected = spy_on(chain, 'simulate_fight', returns=Record({'won': False, 'min_hp': 20, 'how': 'dies', 'ticks': 10, 'bites_used': 2}))
    result = chain.fight_chain([foe, foe], fighter(), 20, 50, [12, 12])
    expect(result.ok).to_be(False)
    expect('foe 1 of 2' in result.why).to_be(True)
    expected.mock_return_value(Record({'won': True, 'min_hp': 40, 'end_hp': 40, 'bites_used': 0,
                                      'bites_left': [12, 12], 'done': [1], 'prayer_left': None}))
    casts = Record({'runes': {'air rune': 5, 'mind rune': 5}, 'wielded': [], 'max_casts': 1,
                    'choose': lambda magic, count, worn: 'Wind Strike'})
    expect(chain.fight_chain([foe], lambda f: fighter(), 50, 50, [12, 12], casts=casts).ok).to_be(True)


test('mixed melee and zap pricing and chained spell fights retain the same resource and reserve rules', mixed_attacks_and_chains)

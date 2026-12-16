"""Live combat observes supplies and confirms both retreat and teleport landings."""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile
from rs2004.quests.engine.types import quest_step
from rs2004.quests.exec import fight, room, walkout
from rs2004.quests.engine import stranded


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def bank_room():
    from rs2004.quests.exec.steps import execute_step
    scene = Scene(Tile(3000, 3000, 0))
    stub(room, stackable_ids=None)
    spy_on(room.reader, 'obj_catalog', returns=[])
    expect(room.cache_stackable(1)).to_be(False)
    spy_on(room.reader, 'obj_catalog', returns=[Record({'id': 995, 'stackable': True})])
    expect(room.cache_stackable(995)).to_be(True)
    for i in range(28):
        scene.item(1, 'Key')
    policy = Record({'caps': [Record({'id': 1, 'qty': 1})]})

    def deposit(predicate):
        scene.pack = [item for item in scene.pack if not predicate(item.name, item.id)]
        yield

    def withdraw(id, qty):
        for i in range(qty):
            scene.item(id, 'Key')
        return True
        yield

    spy_on(room.bank, 'deposit_all_matching', impl=deposit)
    draw = spy_on(room.bank, 'withdraw_x_by_id', impl=withdraw)
    result = run_wait(room.deposit_for_room(2, policy, scene.log))
    expect(result.ok).to_be(True)
    expect(len(scene.pack)).to_be(1)
    expect(room.pack_name(100)).to_be('')
    expect(run_wait(room.deposit_for_room(2, policy, scene.log)).trims).to_equal([])
    spy_on(room.bank, 'backpack_ready', impl=answer(True))
    from rs2004.bank import banking
    spy_on(banking, 'open', impl=answer(True))
    actual_room_rule = room.room_for_withdraw
    spy_on(room, 'room_for_withdraw', impl=answer(Record({'ok': False})))
    expect(run_wait(execute_step(quest_step('withdraw', bank=scene.at, room=policy, items=[{'id': 2, 'qty': 1}]), [], scene.log))).to_be(False)
    # Later calls exercise the actual room calculation after the executor refusal.
    stub(room, room_for_withdraw=actual_room_rule)
    for i in range(27):
        scene.item(1, 'Key')
    draw.mock_implementation(answer(False))
    expect(run_wait(room.deposit_for_room(2, policy, scene.log)).ok).to_be(False)
    for i in range(28):
        scene.item(1, 'Key')
    step = quest_step('withdraw', items=[{'id': 1, 'qty': 1}], room=policy)
    expect(run_wait(room.room_for_withdraw(step, scene.log)).ok).to_be(True)
    scene.pack = []
    for i in range(28):
        scene.item(1, 'Key')
    step.items = [{'id': 2, 'qty': 1}]
    expect(run_wait(room.room_for_withdraw(step, scene.log)).ok).to_be(False)
    for i in range(28):
        scene.item(1, 'Key')
    draw.mock_implementation(withdraw)
    expect(run_wait(room.room_for_withdraw(step, scene.log)).ok).to_be(True)
    expect(run_wait(room.room_for_withdraw(step, scene.log)).trims).to_equal([])
    scene.pack = []
    for i in range(28):
        scene.item(3, 'Other')
    expect(run_wait(room.deposit_for_room(2, policy, scene.log)).trims).to_equal([])


test('bank room deposits retain requested counts and report failed redraws before withdrawing a kit', bank_room)


def live_combat():
    scene = Scene(Tile(3000, 3000, 0))
    spy_on(fight._core, 'get_local_player', returns=Record({'animation': -1}))
    spy_on(fight.game, 'facing', returns=('npc', 10))
    spy_on(fight.reachability, 'probeable', returns=True)
    spy_on(fight.reachability, 'can_reach', returns=False)
    scene.item(379, 'Lobster', actions=['Eat'])
    first = scene.npc('Man', ['Attack'], id=1)
    first.index = 10
    first.health = 10
    first.max_health = 10
    first.in_combat = False
    first.targets_me = lambda: False
    first.targets_another_player = lambda: False
    first.noted = False
    spy_on(fight.npcs, 'all', impl=lambda: scene.npcs)
    env = fight.live_env(first, 'melee')
    expect(env.look().food).to_be(1)
    expect(run_wait(env.attack())).to_be(True)
    expect(run_wait(env.protect())).to_be(False)
    spy_on(fight.prayer, 'active', returns=True)
    expect(run_wait(env.protect())).to_be(True)
    expect(run_wait(env.upkeep())).to_be(False)
    expect(run_wait(env.tick())).to_be(True)
    expect(env.retarget()).to_be(False)
    second = scene.npc('Guard', ['Attack'], id=9)
    second.index = 11
    second.targets_me = lambda: True
    second.targets_another_player = lambda: False
    second.health = 10
    second.max_health = 10
    second.in_combat = False
    expect(env.retarget()).to_be(True)
    expect(env.resume()).to_be(True)
    scene.npcs = []
    expect(env.resume()).to_be(False)
    expect(env.look().alive).to_be(False)
    scene.npcs = [first]
    step = quest_step('fight', npc='Man', anchor=scene.at)
    expect(fight.pick_target(step, 16)).to_be(first)
    expect(fight.price_for(1, step).peak_hit >= 0).to_be(True)
    expect(fight.price_for(99999, step).peak_hit).to_be(0)
    spy_on(fight, 'nearest_bank_reachable', returns=None)
    expect(run_wait(fight.walk_out(quest_step('fight'), scene.log))).to_be(False)
    spy_on(fight, 'live_env', returns=env)
    end = spy_on(fight, 'fight_loop', impl=answer(Record({'outcome': 'won'})))
    expect(run_wait(fight.run_fight_step(step, scene.log))).to_be(True)
    end.mock_implementation(answer(Record({'outcome': 'left', 'why': 'out of food'})))
    spy_on(fight, 'leave_fight', impl=answer('walked out'))
    expect(run_wait(fight.run_fight_step(step, scene.log))).to_be(False)
    expect(fight.take_lost_fight()).to_be('out of food; walked out')
    expect(fight.take_lost_fight()).to_be_null()

    def broken(*args):
        raise RuntimeError('interrupted')
        yield

    end.mock_implementation(broken)
    try:
        run_wait(fight.run_fight_step(step, scene.log))
        expect(False).to_be(True)
    except RuntimeError:
        pass
    scene.npcs = []
    expect(run_wait(fight.run_fight_step(step, scene.log))).to_be(False)
    scene.at = Tile(3100, 3000, 0)
    scene.walk_ok = False
    expect(run_wait(fight.run_fight_step(step, scene.log))).to_be(False)


test('the live combat boundary tracks targets and records a lost fight only after confirmed retreat', live_combat)


def exits():
    scene = Scene(Tile(3000, 3000, 0))
    teleport_out = fight.teleport_out
    spy_on(fight.game, 'auto_retaliate_on', returns=True)
    off = spy_on(fight.game, 'set_auto_retaliate')
    step = quest_step('fight', escape='always', retreat=Tile(3100, 3000, 0))
    tele = spy_on(fight, 'teleport_out', impl=answer(True))
    expect(run_wait(fight.leave_fight(step, 10, scene.log))).to_be('teleported out')
    tele.mock_implementation(answer(False))
    expect(run_wait(fight.leave_fight(step, 10, scene.log))).to_be('walked out')
    scene.walk_ok = False
    expect(run_wait(fight.leave_fight(step, 10, scene.log))).to_be('no way out landed')
    step.escape = 'risk'
    tele.mock_implementation(answer(True))
    expect(run_wait(fight.leave_fight(step, 1, scene.log))).to_be('teleported out after the walk failed')
    expect(len(off.calls) > 0).to_be(True)
    stub(fight, teleport_out=teleport_out)
    spy_on(fight, 'escape_teleports', returns=[])
    expect(run_wait(fight.teleport_out(scene.log))).to_be(False)
    spy_on(fight, 'escape_teleports', returns=[{'kind': 'teleport'}])
    hop = spy_on(fight, 'execute_teleport_hop', impl=answer(False))
    scene.main_modal = 1
    expect(run_wait(fight.teleport_out(scene.log))).to_be(False)
    expect(len(hop.calls)).to_be(fight.ESCAPE_SENDS)
    hop.mock_implementation(answer(True))
    expect(run_wait(fight.teleport_out(scene.log))).to_be(True)


test('combat exits turn retaliation off, retry teleport failures and fall back between walking and teleporting', exits)


class FightEnvironment:
    def __init__(self, mode):
        self.mode = mode
        self.clock = 0
        self.turns = 0
        self.view = Record({'alive': True, 'npc_id': 1, 'hp': 100, 'max_hp': 100, 'food': 5,
                            'food_heal': 60, 'health': 100, 'total': 100, 'in_combat': True,
                            'swung': False, 'other_attacker': False, 'unreachable': False})

    def look(self):
        return self.view

    def now(self):
        return self.clock

    def tick(self):
        self.clock += 10000
        if self.mode == 'won':
            self.view.alive = False
        return self.mode not in ['stopped', 'topup_stopped']
        yield

    def attack(self):
        return self.mode != 'refused'
        yield

    def protect(self):
        return False
        yield

    def upkeep(self):
        return self.mode == 'topup_stopped'
        yield

    def retarget(self):
        self.turns += 1
        return self.turns == 1

    def resume(self):
        return False


def bounded_loop():
    options = Record({'peak_hit': 10, 'priced': 1, 'label': 'guard', 'budget_ms': 40000, 'log': lambda text: None})
    for mode, outcome in [('won', 'won'), ('refused', 'dropped'), ('stopped', 'stopped'), ('timeout', 'timeout')]:
        env = FightEnvironment(mode)
        expect(run_wait(fight.fight_loop(env, options)).outcome).to_be(outcome)
    env = FightEnvironment('timeout')
    env.view.hp = 1
    env.view.food = 0
    expect(run_wait(fight.fight_loop(env, options)).outcome).to_be('refused')
    env = FightEnvironment('topup_stopped')
    env.view.hp = 50
    expect(run_wait(fight.fight_loop(env, options)).outcome).to_be('stopped')
    for action, outcome in [('leave', 'left'), ('drop', 'dropped'), ('retarget', 'timeout'), ('attack', 'timeout')]:
        spy_on(fight, 'decide_fight', returns=Record({'action': action, 'why': action}))
        expect(run_wait(fight.fight_loop(FightEnvironment('timeout'), options)).outcome).to_be(outcome)


test('combat loops bound time and distinguish victory, refused attacks, interruption and retreat', bounded_loop)


def stranded_exit():
    scene = Scene(Tile(3000, 3000, 0))
    scene.item(995, 'Coins', 10)
    ledger = stranded.StrandLedger()
    bank = {'tile': {'x': 3100, 'z': 3000, 'level': 0}}
    spy_on(walkout, 'nearest_banks', returns=[bank])
    path = spy_on(walkout.navigator, 'find_path', returns=Record({'ok': False, 'reason': 'unreachable'}))
    expect(walkout.bank_route(scene.at)).to_be('stranded')
    path.mock_return_value(Record({'ok': False, 'reason': 'budget'}))
    expect(walkout.bank_route(scene.at)).to_be('unknown')
    path.mock_return_value(Record({'ok': False, 'reason': 'unreachable'}))
    spy_on(walkout, 'payable_teleports', returns=[])
    expect(run_wait(walkout.leave_strand([], ledger, scene.log))).to_be(False)
    expect(ledger.held(scene.at, walkout.time.time() * 1000)).to_be('no route back to a bank')
    expect(run_wait(walkout.leave_strand([], ledger, scene.log))).to_be(False)
    ledger = stranded.StrandLedger()
    pocket = Record({'name': 'cell', 'contains': lambda tile: tile.x == 3000, 'leave': answer(False)})
    module = Record({'pockets': [pocket]})
    expect(run_wait(walkout.leave_strand([module], ledger, scene.log))).to_be(False)
    expect(ledger.leave_held('cell', scene.at, walkout.time.time() * 1000)).to_be(True)
    spy_on(walkout, 'payable_teleports', returns=[{'kind': 'teleport'}])

    def teleport(*args):
        scene.at = Tile(3200, 3000, 0)
        return True
        yield

    spy_on(walkout, 'execute_teleport_hop', impl=teleport)
    expect(run_wait(walkout.leave_strand([], stranded.StrandLedger(), scene.log))).to_be(True)
    scene.at = Tile(3000, 3000, 0)

    def leave_cell(log):
        scene.at = Tile(3001, 3000, 0)
        path.mock_return_value(Record({'ok': True}))
        return True
        yield

    pocket.leave = leave_cell
    expect(run_wait(walkout.leave_strand([module], stranded.StrandLedger(), scene.log))).to_be(True)


test('stranded exits distinguish exhausted searches from proof of no bank route and verify movement out', stranded_exit)

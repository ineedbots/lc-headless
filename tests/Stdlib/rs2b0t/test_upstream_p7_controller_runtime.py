"""AccountLevelerController.test.ts, adapted to the host's tick hooks and generator waits (rs2b0t, MIT)."""

import _core
import bots.account_leveler.bot as controller
from bots.account_leveler.bot import AccountLeveler
from bots.account_leveler.record import Record
from bots.account_leveler.planner import empty_memory, enabled_skills
from bots.account_leveler.supplies import SupplyStockError, SupplyUnavailableError
from rs2004.settings import SettingsBag, settings_store


def snapshot():
    return Record({'levels': {skill: 10 if skill == 'hitpoints' else 1 for skill in enabled_skills},
                   'stock': {'coins': 100000}, 'quests': {}, 'bank_ready': True,
                   'target': 40, 'wilderness': False, 'now': _core.step_time()})


def activity(combat=True, needs=None):
    return Record({'id': 'lumbridge-chickens' if combat else 'fish-shrimps', 'label': 'training',
                   'objective': 'attack', 'script': 'AutoFighter' if combat else 'Fisher',
                   'combat': combat, 'settings': {}, 'needs': needs or []})


def resolved(value=None):
    if False:
        yield
    return value


def bounded_failure_evidence():
    bot = AccountLeveler()
    bot._session = Fake(plan=activity())
    bot._phase, bot._status, bot._detail = 'activity', 'training', 'x' * 1200
    bot._actions = Fake(destination=Tile(3200, 3201, 0))
    bot._activity = Fake(child=Fake(stall_details=lambda: 'waiting for a swing' * 100), current_task='fight')
    spy_on(inventory, 'items', lambda: [Fake(id=379, count=1) for index in range(35)])
    spy_on(equipment, 'items', lambda: [Fake(id=1333, count=1) for index in range(20)])
    spy_on(bot, '_save', lambda: None)
    bot._record_failure('child stalled')
    evidence = bot._last_failure.evidence
    assert evidence['phase'] == 'activity' and evidence['plan_id'] == 'lumbridge-chickens'
    assert evidence['child_task'] == 'fight' and len(evidence['child_detail']) == 1000
    assert len(evidence['detail']) == 1000
    assert len(evidence['inventory']) == 28 and len(evidence['equipment']) == 14
    bot._activity.child.stall_details = lambda: 1 / 0
    assert bot.failure_evidence() == {'unavailable': True}


test('leveler failures retain bounded plan, child-task and item evidence without masking callback errors', bounded_failure_evidence)


class Child:
    def __init__(self):
        self.child = None
        self.outcome = None
        self.calls = 0
        self.stops = 0
        self.starts = []

    def start(self, manifest, overrides):
        self.starts.append([manifest, overrides])
        return None
        yield

    def loop(self):
        self.calls += 1
        return None
        yield

    def stop(self):
        self.stops += 1

    def interrupt(self, reason):
        self.outcome = Record({'kind': 'interrupted', 'reason': reason})


class Controller(AccountLeveler):
    def __init__(self):
        AccountLeveler.__init__(self)
        self.snap = snapshot()
        self.settings = SettingsBag({'market_axes': False})
        self._activity = Child()
        self._shopping_checked = True
        self.logs = []
        self.bind_log(self.logs.append)
        self.saved = 0
        self._supplies = Record({'bank': lambda: resolved(True), 'walk': lambda tile: resolved(True)})

    def _snapshot(self):
        return self.snap

    def _save(self):
        self.saved += 1

    def _observe(self):
        pass

    def _eat(self):
        if False:
            yield

    def train(self, plan):
        self._session.start(plan, _core.step_time(), lambda: 0)
        self._phase = 'train'


def setup():
    spy_on(game, 'scene_ready', returns=True)
    spy_on(game, 'tile', returns=Tile(3222, 3222))
    spy_on(game, 'in_combat', returns=False)
    spy_on(bank, 'is_open', returns=False)
    spy_on(bank, 'ready', returns=False)
    spy_on(bank, 'items', returns=[])
    spy_on(bank, 'close', impl=lambda: resolved(True))
    spy_on(inventory, 'count', returns=0)
    spy_on(controller, 'provision', impl=lambda *args: resolved())




def failed_sale():
    setup()
    bot = Controller()
    plan = Record({'id': 'sell-seers-surplus:#440', 'label': 'Surplus', 'objective': 'economy', 'script': 'MarketSeller', 'settings': {}, 'needs': []})
    bot.train(plan)
    bot._activity.outcome = Record({'kind': 'finished', 'reason': 'maker absent'})
    run_wait(bot.loop())
    assert bot._phase == 'bank'
    assert bot._session.memory.cooldowns.get(plan.id) > bot.snap.now
    assert bot._retry is None
    assert bot._activity.stops == 1


def crowd_bank_transition():
    setup()
    bot = Controller()
    plan = activity()
    plan.travel = Tile(3222, 3222)
    bot.train(plan)
    bot._crowded = True
    run_wait(bot.loop())
    from bots.account_leveler.crowding import crowd_key, training_area
    assert bot._phase == 'bank' and bot._retry is None, str(bot._last_failure)
    assert bot._session.memory.cooldowns.get(crowd_key(training_area(plan).spot)) > _core.step_time()
    assert bot.saved >= 1


def wait_for_gear():
    setup()
    bot = Controller()
    plan = activity()
    bot.train(plan)
    clue = Record({'status': 'requirements needed', 'restoring': True})
    bot._activity.child = Record({'solve_clue': clue})
    bot._clue_prepare = 3526
    run_wait(bot.loop())
    assert bot._phase == 'train' and bot._activity.stops == 0
    clue.restoring = False
    run_wait(bot.loop())
    assert bot._phase == 'bank' and bot._activity.stops == 1
    assert bot._clue_prepare is None


def banked_output():
    setup()
    bot = Controller()
    s = snapshot()
    s.stock['iron ore'] = 1000
    s.bank_stock = Record({'iron ore': 900})
    plan = Record({'script': 'Miner', 'objective': 'economy', 'output': {'item': 'Iron ore', 'count': 1000}})
    assert not bot._reached(plan, s)
    s.bank_stock['iron ore'] = 1000
    assert bot._reached(plan, s)
    plan.output = Record({'item': 'Dragonhide body', 'id': 2503, 'count': 1})
    s.bank_stock['dragonhide body'] = 1
    assert not bot._reached(plan, s)
    s.bank_stock['#2503'] = 1
    assert bot._reached(plan, s)


def persistent_abandon():
    setup()
    from bots.account_leveler.clue_task import LevelerClue
    from rs2004.clues import SolveClueHost
    bot = Controller()
    bot._session.memory.cooldowns['clue:3526'] = _core.step_time() + 30000
    task = LevelerClue(SolveClueHost(log=lambda message: None, set_status=lambda message: None, is_food=lambda name: False), bot)
    assert not task.can_loot(3526, Tile(3222, 3222))
    assert task.can_loot(3528, Tile(3222, 3222))
    bot._session.memory.cooldowns['clue:3526'] = 0
    assert task.can_loot(3526, Tile(3222, 3222))


after_each(restore_all)
test('failed market sale cools down and returns to planning', failed_sale)
test('crowd relocation clears queued work and persists the site', crowd_bank_transition)
test('clue handoff waits for stripped gear restoration', wait_for_gear)
test('supplier completion counts banked exact IDs rather than held aliases', banked_output)
test('abandoned trail suppression survives delegated task replacement', persistent_abandon)



def exhausted_production_rotates():
    setup()
    bot = Controller()
    plan = Record({'id': 'supply-steel-bars', 'label': 'Steel bars', 'objective': 'economy', 'script': 'SmelterBot',
                   'settings': {}, 'needs': [{'item': 'Iron ore', 'count': 9}], 'output': {'item': 'Steel bar', 'count': 1000}})
    bot.snap.supplier_only = True
    bot.train(plan)
    run_wait(bot.loop())
    assert bot._phase == 'bank' and bot._retry is None
    assert plan.id in bot._session.memory.recent
    assert bot._pending_plans == []


test('depleted supplier inputs rotate production instead of retrying the same empty recipe', exhausted_production_rotates)



def troll_boot_handoff():
    setup()
    bot = Controller()
    bot.snap.levels['agility'] = 15
    bot.train(activity())
    spy_on(equipment, 'contains', returns=False)
    assert bot._before_clue_step(3526) == 'prepare'
    assert bot._clue_prepare == 3526
    bot._clue_prepare = None
    spy_on(equipment, 'contains', returns=True)
    assert bot._before_clue_step(3526) is None


test('Troll clue access hands off until Climbing boots are worn', troll_boot_handoff)

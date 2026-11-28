"""P4 clue prerequisites and bounded handoff/discard lifecycle."""

from rs2004.clues.executor import ClueExecutor
from rs2004.clues.solve import SolveClue, SolveClueHost
from rs2004.clues.requirements import clue_requirements, missing_clue_requirements
from rs2004.bank import bank


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def requirements():
    expect(clue_requirements(3564)['quests']).to_equal(['Regicide'])
    expect(clue_requirements(3532)['quests']).to_equal(['Legends Quest'])
    expect(clue_requirements(3522)['quests']).to_equal(['Biohazard'])
    expect(clue_requirements(3526)['skills']).to_equal({'agility': 15})
    expect(missing_clue_requirements(3526, {'levels': {'agility': 14}})['skills']).to_equal({'agility': 15})
    expect(missing_clue_requirements(3526, {'levels': {'agility': 15}})['skills']).to_equal({})
    expect(missing_clue_requirements(3532, {'quests': {'Legends Quest': True}})['quests']).to_equal([])
    expect(clue_requirements(-1)).to_equal({'quests': [], 'skills': {}, 'wilderness': False})


test('requirements report sealed quests, jungle access, agility and wilderness without changing data', requirements)


def callback_handoff(action):
    def check():
        chosen = action
        scene = Scene(Tile(3000, 3000, 0))
        scene.item(2713, 'Clue scroll')
        spy_on(event_signal, 'pending', returns=False)
        executor = ClueExecutor()
        result = run_wait(executor.solve_held_clue(scene.log, before_step=lambda id: chosen))
        expect(result).to_be('requirements-needed' if action == 'prepare' else 'abandon')
        expect(scene.has(2713)).to_be(True)
        expect(scene.walks).to_equal([])
    return check


test('a host can request preparation before any clue travel', callback_handoff('prepare'))
test('a policy refusal abandons before any clue travel', callback_handoff('abandon'))


def solver(scene, outcome, retry=False, discard=False):
    host = SolveClueHost(log=scene.log, set_status=scene.log, is_food=lambda name: False, food_name=lambda: '',
                         food_withdraw=lambda: 0, retry_abandoned=retry, discard_abandoned=discard)
    task = SolveClue(host)
    task.banked_this_solve = True
    spy_on(task.executor, 'solve_held_clue', impl=answer(outcome))
    spy_on(event_signal, 'pending', returns=False)
    spy_on(bank, 'is_open', returns=False)
    return task


def restore_before_handoff():
    scene = Scene(Tile(3000, 3000, 0))
    scene.item(2713, 'Clue scroll')
    task = solver(scene, 'requirements-needed')
    task.host.before_step = lambda id: 'prepare'
    # Refused gear restoration must keep ownership and the handoff pending.
    task.stripped_gear = ['Rune scimitar']
    def restoring():
        return None
        yield
    spy_on(task, '_restore_stripped_gear', impl=restoring)
    run_wait(task.execute())
    expect(task.requirements_pending).to_be(True)
    expect(task.validate()).to_be(True)
    run_wait(task.execute())
    expect(task.status == 'requirements needed').to_be(False)
    expect(task.owns_equipment()).to_be(True)
    def restored():
        task.restoring = False
        task.stripped_gear = []
        return None
        yield
    spy_on(task, '_restore_stripped_gear', impl=restored)
    run_wait(task.execute())
    expect(task.status).to_be('requirements needed')
    expect(task.requirements_pending).to_be(False)
    expect(task.validate()).to_be(False)
    expect(scene.has(2713)).to_be(True)


test('requirements handoff waits for stripped gear restoration and blocks re-solving the same clue', restore_before_handoff)


def final_retry():
    scene = Scene(Tile(3000, 3000, 0))
    scene.item(2713, 'Clue scroll', effect=lambda op: scene.take(2713))
    task = solver(scene, 'abandon', True, True)
    run_wait(task.execute())
    expect(task.status).to_be('retrying clue')
    expect(task.recovery_pending).to_be(True)
    expect(scene.has(2713)).to_be(True)
    spy_on(task, '_bank_first', impl=answer(True))
    def restore(*args):
        task.restoring = False
        task.stripped_gear = []
        return None
        yield
    spy_on(task, '_restore_stripped_gear', impl=restore)
    run_wait(task.execute())
    expect(task.status).to_be('abandoned')
    expect(scene.has(2713)).to_be(False)
    expect(task.can_loot(2713, scene.at)).to_be(False)
    expect(task.can_loot(2713, Tile(3001, 3000, 0))).to_be(True)
    expect(task.can_loot(2715, scene.at)).to_be(True)
    scene.clock += 300000
    expect(task.can_loot(2713, scene.at)).to_be(True)
    expect(task.retried_abandonment).to_be(False)


test('only one final rebuild is allowed; discarded clue is suppressed by ID and tile for five minutes', final_retry)


def discard_refusal(mode):
    def check():
        scene = Scene(Tile(3000, 3000, 0))
        clue = scene.item(2713, 'Clue scroll')
        task = solver(scene, 'abandon', False, True)
        task.abandoned_clue_id = 2713
        task.discard_pending = True
        if mode == 'event':
            spy_on(event_signal, 'pending', returns=True)
        if mode == 'bank':
            spy_on(bank, 'is_open', returns=True)
            spy_on(bank, 'close', impl=answer(False))
        if mode == 'still-open':
            spy_on(bank, 'is_open', returns=True)
            spy_on(bank, 'close', impl=answer(True))
        if mode == 'refused':
            stub(clue, interact=lambda op: False)
        if mode == 'timeout':
            stub(clue, interact=lambda op: True)
        if mode == 'no-tile':
            scene.at = None
        run_wait(task._discard_clue())
        expect(task.discard_pending).to_be(True)
        expect(scene.has(2713)).to_be(True)
    return check


for mode in ['event', 'bank', 'still-open', 'refused', 'timeout', 'no-tile']:
    test('discard remains pending on ' + mode, discard_refusal(mode))

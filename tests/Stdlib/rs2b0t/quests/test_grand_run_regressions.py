"""Regressions found by the concurrent quest run on local revision 289."""

from rs2004 import execution
from rs2004.bank import bank, banking
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog
from rs2004.geometry import Tile
from rs2004.navigation import navigator, reachability
from rs2004.quests.defs.grandtree import decide_at
from rs2004.quests.defs.grandtree.areas import GT_STAGE, GT_TILE
from rs2004.quests.defs.regicide import pass_ as regicide
from rs2004.quests.defs.upass import railings
from rs2004.quests.engine.quest_engine import describe_step
from rs2004.quests.engine.types import QuestSnapshot, quest_step
from rs2004.quests.exec.steps import execute_step


def answer(value):
    def run(*args, **kwargs):
        return value
        yield
    return run


def withdrawals():
    scene = Scene()
    spy_on(banking, 'open', impl=answer(True))
    spy_on(bank, 'backpack_ready', impl=answer(True))
    by_name = spy_on(bank, 'withdraw_x', impl=answer(True))
    by_id = spy_on(bank, 'withdraw_x_by_id', impl=answer(True))
    step = quest_step('withdraw', bank=Tile(2616, 3332, 0), leave_open=True, items=[
        {'name': 'Lobster', 'qty': 4},
        Record({'name': 'Scorpion cage', 'qty': 1, 'id': 456}),
    ])
    expect(describe_step(step)).to_be('withdraw Lobster×4, Scorpion cage×1')
    expect(run_wait(execute_step(step, [], scene.log))).to_be(True)
    expect(by_name.calls[0]).to_equal(('Lobster', 4))
    expect(by_id.calls[0]).to_equal((456, 1))


test('withdrawal logging and execution accept dictionaries and Records together', withdrawals)


def king_guard_pause():
    scene = Scene(GT_TILE.narnode_under)
    snap = QuestSnapshot(journal='in_progress', stage=GT_STAGE.DEFEATED_BLACK_DEMON,
                         tile=scene.at, inv={}, inv_ids={}, free_slots=28)
    step = decide_at(snap, 0)
    scene.npc(step.stop.npc, ['Talk-to'], tile=scene.at)
    scene.chat.pages = ['continue']
    scene.guard_spoke = False
    scene.resumed = False
    scene.resume_at = None

    def continue_page():
        scene.chat.pages = []
        if scene.resumed:
            scene.guard_spoke = True
        else:
            scene.resume_at = scene.clock + 4200
        return True
        yield

    def wait_for_page(cond, timeout_ms=6000):
        deadline = scene.clock + timeout_ms
        while not cond() and scene.clock < deadline:
            scene.clock += 100
            if not scene.resumed and scene.resume_at is not None and scene.clock >= scene.resume_at:
                scene.resumed = True
                scene.chat.pages = ['continue']
        return cond()
        yield

    spy_on(chat_dialog, 'continue_', impl=continue_page)
    spy_on(execution, 'delay_until', impl=wait_for_page)
    expect(run_wait(execute_step(step, [], scene.log))).to_be(True)
    expect(scene.guard_spoke).to_be(True)


test('the stage-140 King conversation continues after the seven-tick guard pause', king_guard_pause)


def regicide_crossings():
    scene = Scene(Tile(2372, 9645, 0))
    scene.crossing = 0
    spy_on(reachability, 'can_reach', returns=False)

    def route(start, dest, **kwargs):
        pending = railings.TO_RAILINGS[scene.crossing:]
        reachable = any([dest == step.stand for step in pending[:1]])
        return Fake(ok=reachable)

    spy_on(navigator, 'find_path', impl=route)
    spy_on(regicide, 'regicide_area', returns='pass')
    spy_on(regicide, 'upass_area', returns='area2')
    stub(regicide, bridge_gear=[])
    taken = []

    def take(log, chain):
        step = railings.outstanding_crossing(chain)
        taken.append(step)
        scene.at = step.lands
        scene.crossing += 1
        return True
        yield

    spy_on(regicide, 'take_next_crossing', impl=take)
    tunnel = spy_on(regicide, 'climb_unicorn_tunnel', impl=answer(True))
    for index in range(len(railings.TO_RAILINGS)):
        expect(run_wait(regicide.enter_tirannwn(scene.log))).to_be(True)
        expect(len(tunnel.calls)).to_be(0)
    expect(taken).to_equal(railings.TO_RAILINGS)
    expect(run_wait(regicide.enter_tirannwn(scene.log))).to_be(True)
    expect(len(tunnel.calls)).to_be(1)


test('Regicide follows every cage, ledge, lock and pipe before the unicorn tunnel with an unloaded scene', regicide_crossings)

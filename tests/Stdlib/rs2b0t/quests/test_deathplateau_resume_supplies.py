"""Death Plateau resumes from journal evidence and recovers banked quest supplies."""

import rs2004.quests.defs.deathplateau as dp
from rs2004.quests.engine.types import QuestSnapshot, QuestProgress, QuestModule
from rs2004.quests.engine.preparation_policy import quest_preparation_request
from rs2004.quests.types import QuestRecord


def snapshot(flags=None):
    return QuestSnapshot(journal='in_progress', bank_known=True, bank={}, bank_ids={}, inv={},
                         inv_ids={dp.DEATH_ITEM.COMBINATION.id: 1}, free_slots=28,
                         progress=QuestProgress(dp.DP_STAGE.UNLOCKED_DOOR, set(flags or [])))


def resume_preparation():
    module = QuestModule(record=QuestRecord(id='death'))
    def request(flags=None, stock=None, progress=True):
        state = QuestProgress(stage=70, flags=set(flags or [])) if progress else None
        return quest_preparation_request(module, None, 'in_progress', stock or {}, {}, state)
    expect([(item.item, item.count) for item in request().items]).to_equal([('Bread', 10), ('Trout', 10)])
    for flag in [dp.DP_FLAG.SUPPLIES, dp.DP_FLAG.GOT_MAP, dp.DP_FLAG.SCOUTED]:
        expect(request([flag]).items).to_be_undefined()
    expect(request(stock={'secret way map': 1}).items).to_be_undefined()
    expect(request(progress=False).items).to_be_undefined()
    # Owning boots does not waive the food delivery.
    expect([item.item for item in request(stock={'spiked boots': 1}).items]).to_equal(['Bread', 'Trout'])
    first = request()
    first.items[0].count = 1
    expect(request().items[0].count).to_be(10)


test('resumed preparation requests Tenzing supplies until delivery is proven', resume_preparation)


def recover_papers():
    for item, flag in [(dp.DEATH_ITEM.ENTRANCE_CERT, dp.DP_FLAG.ENTRANCE_CERT),
                       (dp.DEATH_ITEM.SECRET_MAP, dp.DP_FLAG.GOT_MAP)]:
        state = snapshot([flag])
        state.bank_known = False
        expect(dp.decide(state).kind).to_be('scan_bank')
        state.bank_known = True
        state.bank_ids[item.id] = 1
        step = dp.decide(state)
        expect(step.kind).to_be('withdraw')
        expect(step.items).to_equal([{'id': item.id, 'name': item.name, 'qty': 1}])
        state.free_slots = 0
        expect(dp.decide(state).kind).to_be('deposit')
    state = snapshot([dp.DP_FLAG.SCOUTED])
    state.bank_ids[dp.DEATH_ITEM.SECRET_MAP.id] = 1
    expect(dp.decide(state).kind).to_be('withdraw')
    state.inv_ids[dp.DEATH_ITEM.SECRET_MAP.id] = 1
    expect(dp.decide(state).name).to_be('give map and combination to Denulth')
    state = snapshot([dp.DP_FLAG.ENTRANCE_CERT])
    state.inv_ids[dp.DEATH_ITEM.ENTRANCE_CERT.id] = 1
    expect(dp.decide(state).run).to_be(dp.give_cert_to_dunstan)


test('banked certificate and map are recovered before replacing or handing in papers', recover_papers)


def boots_and_food():
    state = snapshot([dp.DP_FLAG.GIVEN_CERT])
    state.bank_known = False
    expect(dp.decide(state).kind).to_be('scan_bank')
    state.bank_known = True
    state.bank_ids = {dp.DEATH_ITEM.CLIMBING_BOOTS.id: 1, dp.DEATH_ITEM.SPIKED_BOOTS.id: 1}
    expect(dp.decide(state).items[0]['id']).to_be(dp.DEATH_ITEM.SPIKED_BOOTS.id)
    state.bank_ids.pop(dp.DEATH_ITEM.SPIKED_BOOTS.id)
    expect(dp.decide(state).items[0]['id']).to_be(dp.DEATH_ITEM.CLIMBING_BOOTS.id)
    state.inv_ids[dp.DEATH_ITEM.CLIMBING_BOOTS.id] = 1
    expect(dp.decide(state).kind).to_be('grab_ground')
    state.inv_ids[dp.DEATH_ITEM.SPIKED_BOOTS.id] = 1
    expect(dp.decide(state).reason).to_contain('Bread')
    state.inv_ids[dp.DEATH_ITEM.BREAD.id] = 10
    expect(dp.decide(state).reason).to_contain('Trout')
    state.inv_ids[dp.DEATH_ITEM.TROUT.id] = 10
    expect(dp.decide(state).name).to_be('deliver supplies and spiked boots to Tenzing')


test('resume prefers banked spiked boots and retains the local iron-bar fallback', boots_and_food)


def exact_food_counts():
    state = snapshot()
    state.inv = {'bread': 10}
    state.inv_ids[2309] = 2
    state.inv_ids[2310] = 8
    step = dp.source_named(state, 'Bread', 2309, 10)
    expect(step.kind).to_be('deposit')
    expect(step.keep_ids).to_equal([2309])
    expect('bread' in step.keep).to_be(False)
    state.inv = {'bread': 2}
    state.bank_ids[2309] = 5
    step = dp.source_named(state, 'Bread', 2309, 10)
    expect(step.items).to_equal([{'name': 'Bread', 'id': 2309, 'qty': 5}])
    state.inv_ids = None
    state.inv = {'bread': 10}
    expect(dp.source_named(state, 'Bread', 2309, 10)).to_be_null()


test('noted food cannot satisfy unnoted delivery quantities and kept IDs survive cleanup', exact_food_counts)


def recovery_outcomes():
    scene = Scene(dp.TILE.TENZING)
    state = snapshot([dp.DP_FLAG.GIVEN_CERT])
    state.inv_ids[dp.DEATH_ITEM.BREAD.id] = 10
    state.inv_ids[dp.DEATH_ITEM.TROUT.id] = 10
    calls = []
    def door(log):
        calls.append('door')
        return False
        yield
    def talk(stop, log):
        calls.append('talk')
        return True
        yield
    spy_on(dp, 'open_tenzing_door', impl=door)
    spy_on(dp, 'talk_at', impl=talk)
    step = dp.decide(state)
    expect(step.name).to_be('reclaim climbing boots from Tenzing')
    expect(run_wait(step.run(scene.log))).to_be(False)
    expect(calls).to_equal(['door'])
    def open_door(log):
        return True
        yield
    spy_on(dp, 'open_tenzing_door', impl=open_door)
    def refused(stop, log):
        return False
        yield
    spy_on(dp, 'talk_at', impl=refused)
    expect(run_wait(step.run(scene.log))).to_be(False)
    expect(scene.clock).to_be(0)
    spy_on(dp, 'talk_at', impl=talk)
    expect(run_wait(step.run(scene.log))).to_be(False)
    expect(scene.clock).to_be_greater_than_or_equal(3000)
    scene.item(dp.DEATH_ITEM.CLIMBING_BOOTS.id, 'Climbing boots')
    expect(run_wait(step.run(scene.log))).to_be(True)
    state.progress.flags.add(dp.DP_FLAG.SUPPLIES)
    step = dp.decide(state)
    expect(step.name).to_be('get the secret way map from Tenzing')
    expect(run_wait(step.run(scene.log))).to_be(True)


test('boots recovery requires an opened house, dialogue and an observed inventory result', recovery_outcomes)

"""Ikov bow identity, levels and resumed preparation outcomes."""

from rs2004.items import equipment
from rs2004.game import game
from rs2004.quests.defs.ikov import war_kit_step
from rs2004.quests.defs.ikov import fight, supplies
from rs2004.quests.defs.ikov.areas import IKOV_BOWS
from rs2004.quests.engine.types import QuestSnapshot, QuestModule, QuestProgress
from rs2004.quests.engine.preparation_policy import quest_preparation_request
from rs2004.quests.types import QuestRecord


def snapshot():
    return QuestSnapshot(journal='in_progress', stage=30, bank_known=True, inv={}, inv_ids={},
                         bank={}, bank_ids={}, worn=set(), worn_ids=set(), ranged=50)


def bow_selection():
    for bow in IKOV_BOWS:
        snap = snapshot()
        snap.bank_ids[bow.id] = 1
        step = war_kit_step(snap)
        expect(step.kind).to_be('withdraw')
        expect(step.items[0]['id']).to_be(bow.id)
        snap.bank_ids = {}
        snap.inv_ids[bow.id] = 1
        expect(war_kit_step(snap).kind).to_be('custom')
        expect(supplies.supplies_step(snap, False, True, False, 1)).to_be_null()
    snap = snapshot()
    snap.bank_ids = {68: 1, 72: 1, 857: 0}
    expect(war_kit_step(snap).kind).to_be('wait')
    snap.bank_ids = {859: 1}
    snap.ranged = 40
    expect(war_kit_step(snap).reason).to_contain('Ranged 50')
    snap.bank_ids[855] = 1
    expect(war_kit_step(snap).items[0]['id']).to_be(855)
    snap.inv_ids[861] = 1
    snap.ranged = 50
    expect(war_kit_step(snap).kind).to_be('custom')
    snap.worn_ids.add(859)
    chosen = []
    def fire(log, id):
        chosen.append(id)
        return True
        yield
    spy_on(fight, 'fight_fire_warrior', impl=fire)
    # The definition imported the collaborator directly.
    import rs2004.quests.defs.ikov as ikov_module
    spy_on(ikov_module, 'fight_fire_warrior', impl=fire)
    expect(run_wait(war_kit_step(snap).run(lambda message: None))).to_be(True)
    expect(chosen).to_equal([859])


test('warrior selects usable strung bows by exact ID and prefers worn then carried', bow_selection)


def actual_equipping():
    scene = Scene()
    def equip_id(id):
        if any([item.id == id for item in scene.worn]):
            return True
        rows = [item for item in scene.pack if item.id == id]
        if not rows:
            return False
        scene.pack.remove(rows[0])
        scene.worn.append(rows[0])
        return True
        yield
    spy_on(equipment, 'equip_by_id', impl=equip_id)
    spy_on(game, 'set_combat_mode', returns=None)
    scene.item(68, 'Yew shortbow')
    scene.item(78, 'Ice arrows', count=20)
    expect(run_wait(fight.arm_for_the_warrior(scene.log, 857))).to_be(False)
    scene.item(859, 'Magic longbow')
    expect(run_wait(fight.arm_for_the_warrior(scene.log, 859))).to_be(True)
    expect(any([item.id == 859 for item in equipment.items()])).to_be(True)
    expect(any([item.id == 68 for item in scene.pack])).to_be(True)
    scene.worn = [item for item in scene.worn if item.id != 78]
    run_wait(fight.stow_spent_bow(scene.log))
    expect(any([item.id == 859 for item in equipment.items()])).to_be(False)


test('warrior equips the requested ID and stows an empty magic bow', actual_equipping)


def resumed_preparation():
    module = QuestModule(record=QuestRecord(id='ikov'))
    for bow in IKOV_BOWS:
        req = quest_preparation_request(module, None, 'in_progress', {}, {bow.id: 1}, QuestProgress(stage=30))
        expect({skill.skill: skill.level for skill in req.skills}).to_equal({'ranged': bow.ranged})
    req = quest_preparation_request(module, None, 'in_progress', {}, {}, QuestProgress(stage=30))
    expect({skill.skill: skill.level for skill in req.skills}).to_equal({'fletching': 65, 'woodcutting': 60, 'crafting': 10})
    req = quest_preparation_request(module, None, 'in_progress', {}, {}, QuestProgress(stage=40))
    expect(req.skills).to_be_undefined()


test('resumed preparation needs the actual bow level only before the warrior dies', resumed_preparation)



def journal_progress():
    import rs2004.quests.defs.ikov as ikov_module
    state = {'stage': None}
    def read_stage():
        return state['stage']
        yield
    spy_on(ikov_module, 'read_ikov_stage', impl=read_stage)
    expect(run_wait(ikov_module.read_progress())).to_be_null()
    state['stage'] = 40
    progress = run_wait(ikov_module.read_progress())
    expect(progress.stage).to_be(40)
    expect(progress.flags).to_equal(set())


test('Ikov progress preserves an unknown journal and exposes a known resume stage', journal_progress)

"""Shared supply and recovery regressions from rs2b0t 8210032 (#1440)."""

from rs2004.catalogs.combat import food_heal_amount
from rs2004.catalogs.item_name import item_name
from rs2004.catalogs.record import Record
from rs2004.quests.engine.preparation_policy import quest_preparation_request
from rs2004.quests.engine.types import QuestModule, QuestSnapshot
from rs2004.quests.types import QuestRecord
from rs2004.quests.food import food_allowance, carried_rations, draw_quest_rations
from rs2004.quests.pickaxe import quest_pickaxe
from rs2004.quests.defs.eadgar.patrols import safe_run, patrols, storeroom_legs


def usable_tools():
    snap = QuestSnapshot(inv_ids={1265: 1}, bank_ids={1275: 1}, bank_known=True, mining=1, attack=1)
    expect(quest_pickaxe(snap).id).to_be(1265)
    snap.mining = 41
    expect(quest_pickaxe(snap).id).to_be(1275)
    expect(quest_pickaxe(snap).carried).to_be(False)
    expect(quest_pickaxe(snap, carried_only=True).id).to_be(1265)
    expect(quest_pickaxe(snap, wield=True).id).to_be(1265)
    snap.inv_ids = {1269: 1}
    snap.attack = 5
    expect(quest_pickaxe(snap, wield=True).id).to_be(1269)
    snap.worn_ids = {1275}
    expect(quest_pickaxe(snap).carried).to_be(True)
    snap.mining = 1
    snap.inv_ids = {}
    expect(quest_pickaxe(snap)).to_be(None)


test('quest tools respect effective Mining, wield requirements and exact item IDs', usable_tools)


def mixed_rations():
    module = QuestModule(record=QuestRecord(id='crest'))
    stock = {'tuna': 50, 'shark': 4, 'lobster': 6}
    request = quest_preparation_request(module, 'Trout', 'in_progress', stock)
    expect(request.food.item).to_be('Shark')
    expect(request.food.count).to_be(4)
    expect([(item.item, item.count) for item in request.items]).to_equal([('Lobster', 6)])
    allowance = food_allowance([Record({'id': 333, 'name': 'Trout', 'count': 8}),
                               Record({'id': 385, 'name': 'Shark', 'count': 3})], 8)
    expect(allowance).to_equal({385: 3, 333: 5})
    snap = QuestSnapshot(inv_ids={333: 2}, bank_ids={385: 3, 379: 3}, bank_known=True)
    expect(carried_rations(snap)).to_be(2)
    draw = draw_quest_rations(snap, 8, Tile(3093, 3243))
    expect(draw.items).to_equal([{'id': 385, 'name': 'Shark', 'qty': 3}])
    snap.bank_known = False
    expect(draw_quest_rations(snap, 8, None).kind).to_be('scan_bank')


test('mixed quest kits keep stronger food and exclude ingredients reserved for Caleb', mixed_rations)


def readable_labels_and_healing():
    expect(item_name(385, ' unknown item ')).to_be('Shark')
    expect(item_name(385, ' Local shark ')).to_be('Local shark')
    expect(item_name(-1)).to_be('item -1')
    expect(item_name(386)).to_be('Shark (noted)')
    expect(food_heal_amount('Anchovies')).to_be(3)
    expect(food_heal_amount('Bread')).to_be(4)
    expect(food_heal_amount('1/2 plain pizza')).to_be(5)
    expect(food_heal_amount('Curry')).to_be(19)
    expect(food_heal_amount('Manta ray')).to_be(22)


test('failure labels preserve observed names and use corrected healing values', readable_labels_and_healing)


def patrol_windows():
    leg = storeroom_legs[0]
    expect(safe_run(leg.guards, leg.tiles, {}, {})).to_be(False)
    previous = {id: patrols[id][0] for id in leg.guards}
    current = {id: patrols[id][1] for id in leg.guards}
    expect(safe_run(leg.guards, leg.tiles, previous, previous)).to_be(False)
    # A complete observed circuit must contain both a safe crossing and an unsafe one.
    safe = 0
    unsafe = 0
    for tick in range(240):
        previous = {id: patrols[id][tick % len(patrols[id])] for id in leg.guards}
        current = {id: patrols[id][(tick + 1) % len(patrols[id])] for id in leg.guards}
        if safe_run(leg.guards, leg.tiles, previous, current):
            safe += 1
        else:
            unsafe += 1
    expect(safe > 0).to_be(True)
    expect(unsafe > 0).to_be(True)


test('storeroom patrols require observed motion and admit bounded safe windows', patrol_windows)


def unbankable_spillover():
    from rs2004.quests.engine.provisioning import spillover_step
    snap = QuestSnapshot(inv={'bloated toad': 1}, inv_ids={2875: 1})
    expect(spillover_step(snap, [])).to_be(None)
    snap.inv['rope'] = 1
    step = spillover_step(snap, [])
    expect(step.kind).to_be('deposit')
    expect(step.keep_ids).to_contain(2875)
    expect(spillover_step(snap, ['rope'])).to_be(None)


test('unbankable quest objects do not cause repeated spillover trips', unbankable_spillover)


def failed_journal_read():
    from rs2004.quests.engine.quest_engine import QuestEngine
    from rs2004.quests.engine.watchdog import progress_signature
    from rs2004.quests.engine.types import quest_step
    host = Record({'log': lambda message: None, 'skip_pending': lambda: False})
    runner = QuestEngine(host)
    module = QuestModule(record=QuestRecord(id='cook', name="Cook's Assistant"), read_stage=lambda: None)
    snap = QuestSnapshot(journal='in_progress', stage=3)
    pending = Record({'signature': progress_signature(snap), 'stage': 3, 'step': 'failed action'})
    runner._pending_failure = pending
    unknown = snap.with_fields({'stage': None})
    expect(runner._confirm_failure('cook', module, unknown, False)).to_be(False)
    expect(runner._pending_failure is pending).to_be(True)
    expect(runner._journal_wait(quest_step('wait', reason='read journal'), unknown, module, False)).to_be(True)
    spy_on(runner, '_begin_recovery', returns=True)
    expect(runner._confirm_failure('cook', module, snap, False)).to_be(True)
    expect(runner._pending_failure).to_be(None)
    runner._pending_failure = pending
    expect(runner._confirm_failure('cook', module, snap.with_fields({'stage': 4}), False)).to_be(False)
    expect(runner._pending_failure).to_be(None)


test('failed-step confirmation survives an unreadable stage and clears on journal advancement', failed_journal_read)


def quest_failure_reports():
    from rs2004.quests.engine.incidents import QuestIncidents
    from rs2004.quests.engine.types import QuestProgress
    reports = []
    logs = []
    host = Record({'report_quest': reports.append, 'log': logs.append})
    incidents = QuestIncidents(host)
    snap = QuestSnapshot(journal='in_progress', stage=2, progress=QuestProgress(2, {'opened'}))
    incidents.observe('cook', snap)
    for number in range(15):
        incidents.trace('cook', 'action' + str(number), False, 100, dialogue='no preferred option')
    expect(len(incidents.traces['cook'])).to_be(12)
    incidents.report('cook', 'failed step', evidence={'trace': incidents.traces['cook']})
    incidents.report('cook', 'duplicate')
    expect(len(reports)).to_be(1)
    snap.inv['coins'] = 999
    incidents.observe('cook', snap)
    expect(len(reports)).to_be(1)
    snap.progress.flags.add('delivered')
    incidents.observe('cook', snap)
    expect(logs).to_equal([])
    expect(len(reports)).to_be(2)
    expect(reports[0].status).to_be('open')
    expect(reports[1].status).to_be('recovered')
    expect(reports[1].occurrence).to_be(reports[0].occurrence)
    expect(reports[1].evidence['outcome']).to_contain('advanced')
    incidents.report('cook', 'new failure', evidence={})
    incidents.report('cook', 'exhausted recovery', 'blocked')
    incidents.report('cook', 'later failure')
    expect(len(reports)).to_be(4)
    expect(reports[3].status).to_be('blocked')
    expect(reports[2].occurrence == reports[0].occurrence).to_be(False)


test('quest incidents retain bounded evidence, deduplicate retries and recover only on journal progress', quest_failure_reports)



def lighthouse_supplies():
    from rs2004.quests.defs.horror.food import fight_food, is_boss_food
    from rs2004.quests.defs.horror.boss_kit import boss_kit
    expect(is_boss_food('Lobster')).to_be(True)
    expect(is_boss_food('Trout')).to_be(False)
    snap = QuestSnapshot(inv_ids={379: 3}, bank_ids={379: 10}, inv={'lobster': 3}, bank_known=True,
                         magic=59, prayer_level=43, prayer=43, free_slots=20)
    step = fight_food(snap, False)
    expect(step.kind).to_be('withdraw')
    expect(step.items[0]['qty']).to_be(5)
    step = fight_food(snap, True)
    expect(step.kind).to_be('wait')
    expect(step.prepare_food.item).to_be('Lobster')
    step = boss_kit(snap, True, True)
    expect(step.kind).to_be('custom')
    expect('leave the lighthouse' in step.name).to_be(True)
    snap.magic = 1
    expect(boss_kit(snap, True, False).kind).to_be('wait')


test('lighthouse fight rations require strong food and leave sealed pockets to replenish', lighthouse_supplies)

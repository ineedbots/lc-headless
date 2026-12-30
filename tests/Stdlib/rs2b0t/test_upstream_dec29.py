"""Selective rs2b0t 30801719 item, clue and preparation regressions."""

import _core
from rs2004 import execution
from rs2004.bank import bank
from rs2004.banksort import find_quest_junk
from rs2004.catalogs.record import Record
from rs2004.catalogs.combat import food_count
from rs2004.clues.data import challenge_scroll_id, clue_gate
from rs2004.clues.executor import ClueExecutor
from rs2004.clues.requirements import missing_clue_requirements, quest_snapshot
from rs2004.items import InvItem, inventory, equipment
from rs2004.market.catalog import ambiguous_item_name
from rs2004.quests.engine.room import UNBANKABLE_IDS


def item(id, name, count=1, noted=False):
    row = InvItem()
    row.id = id
    row.name = name
    row.count = count
    row.noted = noted
    row.slot = 0
    row._ops = ['Withdraw-1', 'Withdraw-5', 'Withdraw-10', 'Withdraw-All', 'Withdraw-X']
    row._button = True
    row.com = BANK
    return row


def item_forms():
    pack = [item(379, 'Lobster', 2), item(380, 'Lobster', 100, True), item(99, None)]
    spy_on(inventory, 'items', returns=pack)
    expect(inventory.count('lobster')).to_be(102)
    expect(inventory.count('Lobster', 'unnoted')).to_be(2)
    expect(inventory.count('Lobster', 'noted')).to_be(100)
    expect(inventory.first(379, 'unnoted')).to_be(pack[0])
    expect(inventory.first(380, 'unnoted')).to_be_null()
    expect(inventory.contains(380, 'noted')).to_be(True)
    expect(inventory.contains('missing', 'any')).to_be(False)
    expect(food_count(pack, ['lobster', 'slice of cake'])).to_be(1)
    expect(lambda: inventory.count('Lobster', 'other')).to_throw()
    expect(2528 in UNBANKABLE_IDS).to_be(True)


test('inventory form selectors distinguish usable items, notes, IDs and nameless rows', item_forms)


def exact_bow():
    spy_on(equipment, 'equip_by_id', impl=lambda id: result(id == 861))
    expect(run_wait(equipment.equip('Magic shortbow'))).to_be(True)
    spy_on(inventory, 'items', returns=[item(123, 'Helmet', noted=True)])
    spy_on(equipment, 'items', returns=[])
    expect(run_wait(equipment.equip('Helmet'))).to_be(False)
    expect(run_wait(equipment.equip_by_id(123))).to_be(False)


def result(value):
    return value
    yield


test('equipment uses canonical bow IDs and refuses noted gear', exact_bow)


def note_ack():
    spy_on(bank, 'is_open', returns=True)
    spy_on(bank, 'root', returns=5292)
    state = {'mode': 0, 'accepted': True, 'reply': True, 'closed': False, 'clicks': []}
    spy_on(_core, 'get_varp', impl=lambda id: state['mode'])

    def click(text, root):
        state['clicks'].append(text)
        if state['reply']:
            state['mode'] = int(text == 'Note')
        return state['accepted']

    spy_on(_core, 'click_text', impl=click)
    spy_on(execution, 'delay_until', impl=lambda predicate, timeout_ms=6000: result(predicate()))
    expect(run_wait(bank.set_note_mode(False))).to_be(True)
    expect(state['clicks']).to_equal([])
    expect(run_wait(bank.set_note_mode(True))).to_be(True)
    state['reply'] = False
    expect(run_wait(bank.set_note_mode(False))).to_be(False)
    state['accepted'] = False
    expect(run_wait(bank.set_note_mode(False))).to_be(False)
    spy_on(bank, 'is_open', returns=False)
    expect(run_wait(bank.set_note_mode(True))).to_be(False)


test('bank note selection requires server state and does not click the selected mode', note_ack)


def ambiguous_withdrawal():
    spy_on(bank, 'withdraw_x_by_id', impl=lambda id, count, lands_as_id=None: result(True))
    spy_on(bank, 'items', returns=[item(293, 'A key'), item(298, 'A key')])
    expect(ambiguous_item_name(' Herb ')).to_be(True)
    expect(ambiguous_item_name('Lobster')).to_be(False)
    expect(run_wait(bank.withdraw_x('A key', 1))).to_be(False)
    spy_on(bank, 'items', returns=[item(199, 'Herb')])
    expect(run_wait(bank.withdraw_x('Herb', 1))).to_be(True)
    expect(run_wait(bank.withdraw_x('Missing', 1))).to_be(False)
    expect(run_wait(bank.withdraw_x('Missing', 0))).to_be(True)
    expect(lambda: run_wait(bank.withdraw_x('Lobster', 1, 'any'))).to_throw()


test('multiple bank variants require IDs while unique legacy name selections keep working', ambiguous_withdrawal)


def withdrawal_forms():
    from rs2004.market import catalog as module
    cat = Fake(noted_of={379: 380})
    calls = []
    spy_on(module, 'live_catalog', returns=cat)
    spy_on(bank, 'items', returns=[item(379, 'Lobster')])

    def withdraw(id, count, lands_as_id=None):
        calls.append((id, count, lands_as_id))
        return True
        yield

    spy_on(bank, 'withdraw_x_by_id', impl=withdraw)
    expect(run_wait(bank.withdraw_x('Lobster', 5, 'noted'))).to_be(True)
    expect(run_wait(bank.withdraw_x(379, 1))).to_be(True)
    expect(calls).to_equal([(379, 5, 380), (379, 1, 379)])
    cat.noted_of = {}
    expect(run_wait(bank.withdraw_x(379, 5, 'noted'))).to_be(False)
    expect(run_wait(bank.withdraw_x(999, 5))).to_be(False)
    expect(len(calls)).to_be(2)


test('counted withdrawals resolve the exact note ID and reject unavailable forms', withdrawal_forms)


def serial_stall():
    row = item(1511, 'Logs')
    row._ops = ['Deposit-1', None, None, 'Deposit-All']
    spy_on(bank, 'is_open', returns=True)
    spy_on(bank, 'side_items', returns=[row])
    spy_on(_core, 'has_inventory', returns=True)
    click = spy_on(_core, 'inv_button', returns=True)
    spy_on(execution, 'delay_until', impl=lambda predicate, timeout_ms=6000: result(False))
    run_wait(bank.deposit_all_matching(lambda name, id: True, stop_on_stall=True))
    expect(len(click.calls)).to_be(1)


test('serial deposits can stop after the first unacknowledged batch', serial_stall)


def clue_gates():
    for status in ['unknown', 'not_started']:
        expect(clue_gate(2811, lambda name: status)).not_.to_be_null()
    expect(clue_gate(2811, lambda name: 'in_progress')).to_be_null()
    expect(clue_gate(2815, lambda name: 'in_progress')).not_.to_be_null()
    for id in [2815, 3582, 3584, 3614, 3615]:
        expect(clue_gate(id, lambda name: 'complete')).to_be_null()
        expect(clue_gate(id, lambda name: 'unknown')).not_.to_be_null()
    rows = [Record({'name': 'Waterfall Quest', 'status': 'in_progress'})]
    state = quest_snapshot(rows)
    expect(missing_clue_requirements(2811, state)['quests']).to_equal([])
    state['levels'] = {'agility': 9}
    expect(missing_clue_requirements(2805, state)['skills']).to_equal({'agility': 10})
    state['levels']['agility'] = 10
    expect(missing_clue_requirements(2805, state)['skills']).to_equal({})
    expect(challenge_scroll_id(2841)).to_be(2842)
    expect(challenge_scroll_id(100)).to_be_null()


test('clue gates distinguish starting Waterfall from completing other quests', clue_gates)


def repeated_challenge():
    from rs2004.clues import executor as module
    executor = ClueExecutor()
    state = {'pack': [item(2841, 'Clue'), item(2842, 'Challenge')]}
    spy_on(inventory, 'items', impl=lambda: state['pack'])
    spy_on(module.event_signal, 'pending', returns=False)
    spy_on(module.sustain, 'run', impl=lambda: result(None))
    spy_on(module, '_drain_chat', impl=lambda: result(None))

    def answer(step, log):
        state['pack'] = [item(2841, 'Clue')]
        return True
        yield

    spy_on(module, '_answer_challenge_if_open', impl=answer)
    spy_on(execution, 'delay_until', impl=lambda predicate, timeout_ms=6000: result(predicate()))
    step = {'type': 'talk', 'id': 2841}
    expect(run_wait(executor._solve_step(step, lambda text: None, lambda n: None, None))).to_be(True)


test('consumed challenge is progress when the next clue repeats its ID', repeated_challenge)


def safe_junk():
    rows = [Record({'id': id}) for id in [769, 1586, 1588, 272, 3148, 2959, 2146]]
    found = find_quest_junk(rows, lambda name: 'unknown')
    expect([row.id for row in found if row.droppable]).to_equal([2959, 3148])
    expect([row.id for row in found if row.quest is not None]).to_equal([272, 2146])
    expect(all([row.droppable for row in find_quest_junk(rows, lambda name: 'complete')])).to_be(True)
    expect(any([row.id in [769, 1586, 1588] for row in found])).to_be(False)
    from bots.bank_sorter import quest_categories, report_line
    expect(quest_categories(found)[3148]).to_be('junk')
    expect('#272 keep' in report_line(found)).to_be(True)


test('junk cleanup preserves partner handoffs and gates quest materials on completion', safe_junk)


def preparation():
    from rs2004.quests.engine.preparation_policy import quest_preparation_request, quest_food_request
    from rs2004.quests.engine.types import QuestModule
    from rs2004.quests.types import QuestRecord
    from rs2004.quests.defs.shieldofarrav.journal import SOA_STAGE
    from rs2004.quests.defs.horror.areas import HD_STAGE
    from rs2004.quests.defs.horror.journal import HD_FLAG
    module = QuestModule(record=QuestRecord(id='horror'))
    request = quest_preparation_request(module, None, 'not_started')
    expect({s.skill: s.level for s in request.skills}['smithing']).to_be(34)
    stocked = quest_preparation_request(module, None, 'not_started', {'nails': 8})
    expect(stocked.skills).to_be_null()
    progress = Record({'stage': HD_STAGE.STARTED, 'flags': set([HD_FLAG.BRIDGE])})
    expect(quest_preparation_request(module, None, 'in_progress', progress=progress).skills).to_be_null()
    module.record.id = 'blackarmgang'
    for stage in [SOA_STAGE.PHOENIX_JOINED, SOA_STAGE.BLACKARM_JOINED]:
        expect(quest_preparation_request(module, None, 'in_progress', progress=Record({'stage': stage}))).to_be_null()
    module.record.id = 'waterfall'
    module.food = 8
    expect(quest_food_request(module, None, {})).to_be_null()
    expect(quest_food_request(module, None, {'cake': 8}).item).to_be('Cake')
    expect(quest_preparation_request(module, None, 'not_started', {'cake': 8}).food).to_be_null()


test('preparation respects completed Arrav joins, available nails and optional Waterfall food', preparation)


def banked_twigs():
    from rs2004.quests.defs.grandtree import twig_prep
    from rs2004.quests.defs.grandtree.areas import GT_STAGE, GT_PILLARS
    from rs2004.quests.engine.types import QuestSnapshot
    ids = [pillar.obj for pillar in GT_PILLARS]
    snap = QuestSnapshot(stage=GT_STAGE.GIVEN_TWIGS, inv_ids={}, bank_known=False, free_slots=4)
    expect(twig_prep(snap).kind).to_be('scan_bank')
    snap.inv_ids = {ids[0]: 1}
    expect(twig_prep(snap)).to_be_null()
    snap.bank_known = True
    snap.bank_ids = {id: 1 for id in ids}
    step = twig_prep(snap)
    expect(step.kind).to_be('withdraw')
    expect([row.id for row in step.items]).to_equal(ids[1:])
    snap.free_slots = 0
    expect(twig_prep(snap).kind).to_be('deposit')
    snap.bank_ids = {}
    expect(twig_prep(snap)).to_be_null()
    snap.stage = GT_STAGE.UNLOCKED_TRAPDOOR
    expect(twig_prep(snap)).to_be_null()


test('Grand Tree retrieves banked twig IDs before asking the King for replacements', banked_twigs)


def shed_room():
    from rs2004.quests.defs.witchshouse import garden
    scene = Scene(Tile(2936, 3464))
    for n in range(12):
        scene.item(379, 'Lobster', actions=['Eat'])
    expect(run_wait(garden.free_shed_slot())).to_be(False)
    shrimp = scene.item(315, 'Shrimps', actions=['Eat'], effect=lambda op: scene.take(315))
    expect(run_wait(garden.free_shed_slot())).to_be(True)
    expect(scene.has(315)).to_be(False)
    expect(len(scene.pack)).to_be(12)
    scene.pack = [item(1891, 'Cake') for n in range(13)]
    expect(run_wait(garden.free_shed_slot())).to_be(False)
    scene.pack = [item(380, 'Lobster', noted=True) for n in range(13)]
    expect(run_wait(garden.free_shed_slot())).to_be(False)


test('Witch shed frees room using the weakest excess bite while retaining twelve meals', shed_room)


def journal_close():
    from rs2004.quests.defs.knightssword import supplies
    from rs2004.quests.defs import deathplateau
    task = supplies.mix_dough(lambda text: None)
    expect(next(task).count).to_be(2)
    spy_on(supplies.event_signal, 'pending', returns=True)
    expect(run_wait(task)).to_be(False)
    task = deathplateau.read_iou(lambda text: None)
    expect(next(task).count).to_be(2)


test('dough mixing and IOU reading allow queued journal closure to settle', journal_close)

"""Recovery retains quest items, makes real room and selects usable exits."""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile
from rs2004.quests.engine import banked_draw as draw, drop_guard, escape_kit, kit, near_deaths, room, stranded
from rs2004.quests.engine.types import QuestModule, QuestSnapshot, quest_step
from rs2004.quests.fight import escape


def banked_items():
    snap = QuestSnapshot(inv={}, inv_ids={}, bank={'key': 2}, bank_ids={12: 2, 13: 1}, bank_known=True)
    module = QuestModule(tool_ids=[12, 13], decide=lambda s: quest_step('equip', item='Sword') if s.inv_ids.get(12) else quest_step('wait', reason='need key'))
    names = lambda id: 'Key' if id == 12 else 'Other key'
    decision = module.decide(snap)
    step = draw.draw_banked_quest_items(module, snap, decision, names=names)
    expect([line.id for line in step.items]).to_equal([12])
    expect(snap.bank_ids[12]).to_be(2)
    trial = draw.with_one_drawn(snap, 12, 'Key')
    expect(trial.inv_ids[12]).to_be(1)
    expect(trial.bank_ids[12]).to_be(1)
    trial = draw.with_one_drawn(trial, 12, 'Key')
    expect(12 in trial.bank_ids).to_be(False)
    expect('key' in trial.bank).to_be(False)
    expect(draw.with_one_drawn(snap, 13, '').inv_ids[13]).to_be(1)
    expect(draw.draw_banked_quest_items(module, snap, decision, skip=lambda id: True, names=names)).to_be_null()
    expect(draw.draw_banked_quest_items(module, snap.with_fields({'bank_known': False}), decision)).to_be_null()
    expect(draw.draw_banked_quest_items(module, snap, quest_step('done'))).to_be_null()
    expect(draw.draw_banked_quest_items(QuestModule(), snap, decision)).to_be_null()
    expect(draw.step_needs(quest_step('equip', item='KEY'), [12, 13], names)).to_equal([12])
    expect(draw.step_needs(quest_step('wait', reason='later'), [12], names)).to_equal([])
    expect(draw.banks_it(quest_step('deposit', keep=['key'], keep_ids=[]), 12, 'Key')).to_be(False)
    expect(draw.banks_it(quest_step('deposit', keep=[], keep_ids=[]), 12, 'Key')).to_be(True)
    expect(draw.banks_it(decision, 12, 'Key')).to_be(False)
    spy_on(draw.reader, 'item_type', returns={'name': 'Key'})
    expect(draw.name_of(12)).to_be('Key')
    spy_on(draw.reader, 'item_type', returns=Record({'name': 'Sword'}))
    expect(draw.name_of(13)).to_be('Sword')


test('banked quest items change decisions without mutating snapshots or drawing useless alternates', banked_items)


def step_identity():
    at = Tile(1, 2, 0)
    cases = [
        [quest_step('talk', stop=Record({'npc': 'Guide', 'anchor': at})), 'talk|Guide|1,2,0'],
        [quest_step('grab_ground', item='Key', anchor=at), 'grab|Key|1,2,0'],
        [quest_step('pick_loc', loc='Chest', op='Search', item='Key', anchor=at), 'pick|Chest|Search|Key|1,2,0'],
        [quest_step('interact_loc', loc='Door', op='Open', anchor=at), 'loc|Door|Open|1,2,0'],
        [quest_step('use_on', item='Key', target_kind='loc', target='Door', anchor=at), 'use|Key|loc|Door|1,2,0'],
        [quest_step('fight', npc_id=5, anchor=at), 'fight|5|1,2,0'],
        [quest_step('equip', item='Sword'), 'equip|Sword'],
        [quest_step('scan_bank'), 'scan_bank'],
        [quest_step('withdraw', items=[{'name': 'Key', 'qty': 1}, Record({'id': 5, 'qty': 2})]), 'withdraw|Keyx1,5x2'],
        [quest_step('deposit', keep=['Key'], keep_ids=[5]), 'deposit|Key|5'],
        [quest_step('mine_rock', rock='Iron', item='Ore', qty=1), 'mine|Iron|Ore|1'],
        [quest_step('buy', item='Key', qty=1, shop=Record({'npc': 'Seller'})), 'buy|Key|1|Seller'],
        [quest_step('custom', name='unlock'), 'custom|unlock'],
        [quest_step('wait', reason='later'), 'wait|later'],
        [quest_step('done'), 'done'],
    ]
    for step, expected in cases:
        expect(draw.decision_key(step)).to_be(expected)
    expect(draw.tile_key(None)).to_be('')


test('recovery decision identities preserve exact IDs and both withdrawal representations', step_identity)


def room_plans():
    holdings = room.pack_holdings([Record({'id': 1, 'count': 0}), Record({'id': 2, 'count': 3}), Record({'id': 2, 'count': 1})])
    expect(holdings[2].count).to_be(4)
    expect(holdings[2].slots).to_be(2)
    pack = {1: Record({'count': 3, 'slots': 3}), 2: Record({'count': 5, 'slots': 1}), 379: Record({'count': 9, 'slots': 9})}
    policy = Record({'caps': [Record({'id': 1, 'qty': 1}), Record({'id': 2, 'qty': 0})], 'foods': [379], 'food_floor': 5})
    trims = room.plan_room_trims(pack, 5, policy, {1: 2})
    expect([(t.id, t.keep, t.freed) for t in trims]).to_equal([(1, 2, 1), (2, 0, 1), (379, 6, 3)])
    expect('keeping 2' in room.describe_trims(trims)).to_be(True)
    expect(room.plan_room_trims(pack, 0, policy)).to_equal([])
    expect(room.plan_room_trims(pack, 1, Record({'caps': [Record({'id': 2, 'qty': 1})]}))).to_equal([])
    expect(room.plan_room_trims(pack, 1, Record({'caps': [Record({'id': 3, 'qty': 1})]}))).to_equal([])
    expect(room.plan_room_trims(pack, 1, Record({'foods': [2, 379], 'caps': [Record({'id': 379, 'qty': 9})]}))).to_equal([])
    expect(room.withdraw_slots([{'id': 995, 'qty': 5}, {'id': 1, 'qty': 2}, {'qty': 0}], {})).to_be(3)
    expect(room.withdraw_slots([{'id': 995, 'qty': 5}], {995: 1})).to_be(0)
    snap = QuestSnapshot(inv_ids={1: 3, 379: 9, 995: 10, 2875: 1, 4: 0}, free_slots=14)
    expect(room.room_deposit_frees(snap, [1, 379, 995], policy)).to_be(6)
    expect(room.room_deposit_frees(QuestSnapshot(inv_ids={995: 10}, free_slots=27), [])).to_be(1)
    expect([cap.id for cap in room.shed_all_but(snap, [1, 379, 995], 379)]).to_equal([1, 995])
    notes = room.RoomNotes()
    step = quest_step('deposit', room=4, reason='make space')
    expect(notes.note(step, 1, {1: 3}, {'key': 3}) is not None).to_be(True)
    expect(notes.repeat(step, {1: 3}) is not None).to_be(True)
    expect(notes.repeat(step, {1: 2})).to_be_null()
    expect(notes.note(step, 4, {}, {})).to_be_null()
    expect(notes.repeat(step, {})).to_be_null()


test('room planning caps surplus, protects kit counts, counts stacks and suppresses unchanged failed deposits', room_plans)


def kits_and_escape():
    lines = [Record({'id': 1, 'name': 'Sword', 'qty': 1, 'worn': True, 'alts': [Record({'id': 2, 'name': 'Other sword'})]}),
             Record({'id': 995, 'name': 'Coins', 'qty': 10, 'stackable': True})]
    snap = QuestSnapshot(inv_ids={2: 1, 995: 10}, worn_ids=[], bank_known=True, bank_ids={})
    expect(kit.kit_satisfied(lines, snap)).to_be(True)
    expect(kit.resolve_kit_alts(lines, snap)[0].id).to_be(2)
    expect(kit.kit_slots(lines)).to_be(1)
    expect(kit.kit_step('kit', lines, snap)).to_be_null()
    empty = QuestSnapshot(inv_ids={}, bank_ids={}, bank_known=False)
    expect(kit.kit_step('kit', lines, empty).kind).to_be('scan_bank')
    expect(kit.kit_step('kit', lines, empty.with_fields({'bank_known': True})).kind).to_be('wait')
    banked = empty.with_fields({'bank_known': True, 'bank_ids': {1: 1, 995: 10}})
    expect(kit.kit_step('kit', lines, banked).items[1]['stackable']).to_be(True)
    drop_guard.clear_drop_guard()
    drop_guard.guard_modules([QuestModule(record=Record({'id': 'cook'}), keep_from_drop=[0, 1])])
    expect(drop_guard.drop_protected(1)).to_be('cook')
    expect(drop_guard.drop_protected(1, 'cook')).to_be_null()
    expect(drop_guard.drop_protected(None)).to_be_null()
    drop_guard.clear_drop_guard()
    fight = quest_step('fight', escape='always')
    jewel = escape_kit.escape_draw(banked.with_fields({'bank_ids': {2552: 1}, 'free_slots': 1}), fight)
    expect(jewel.items[0].id).to_be(2552)
    expect(escape_kit.escape_draw(banked.with_fields({'inv_ids': {2552: 1}}), fight)).to_be_null()
    expect(escape_kit.escape_draw(banked, quest_step('done'))).to_be_null()
    for hp, food, plan, risky in [[100, 5, 'always', True], [0, 0, 'risk', False], [10, 3, 'risk', True],
                                  [35, 0, 'risk', True], [25, 1, 'risk', True], [80, 4, 'risk', False]]:
        why = escape.walk_out_risk(Record({'hp': hp, 'max_hp': 100, 'food': food, 'peak_hit': 20}), plan)
        expect(why is not None).to_be(risky)
    expect(near_deaths.near_death_hold_until(list(range(30)), 30)).to_be(near_deaths.NEAR_DEATH_WINDOW_MS + 29)


test('kits, drop protection and escape jewellery preserve required supplies and bound repeated near deaths', kits_and_escape)


def stranded_routes():
    at = Tile(3000, 3000, 0)
    far = Tile(3100, 3000, 0)
    ledger = stranded.StrandLedger()
    ledger.note(at, 'no bank', 0)
    expect(ledger.held(at, 1)).to_be('no bank')
    expect(ledger.held(far, 1)).to_be_null()
    ledger.note_leave_failed('cell', at, 0)
    expect(ledger.leave_held('cell', at, 1)).to_be(True)
    ledger.clear_leave('cell')
    expect(ledger.leave_held('cell', at, 1)).to_be(False)
    expect(stranded.left_tile(at, far)).to_be(True)
    expect(stranded.bank_route_verdict([])).to_be('unknown')
    expect(stranded.bank_route_verdict([Record({'ok': True})])).to_be('routable')
    pocket = Record({'contains': lambda tile: tile == at})
    module = QuestModule(record=Record({'id': 'cook'}), pockets=[pocket])
    expect(stranded.pocket_at([module], at)).to_be(pocket)
    expect(stranded.pocket_at([module], far)).to_be_null()
    expect(stranded.pocket_quests([module], at)).to_equal(set(['cook']))
    dest = {'family': 'spell', 'to': {'x': 3100, 'z': 3000, 'level': 0}, 'teleportId': 'spell', 'label': 'safe',
            'requires': {'skills': [{'name': 'magic', 'level': 50}], 'quests': [{'quest': 'cook'}],
                         'items': [{'name': 'Air rune', 'count': 1}, {'name': 'Law rune', 'count': 1}]}}
    jewel = {'family': 'jewellery', 'to': dest['to'], 'teleportId': 'glory', 'label': 'glory', 'itemNameMatch': ['Amulet of glory']}
    spy_on(stranded, 'teleports', returns=[{'family': 'other'}, dest, jewel, jewel])
    pack = Record({'from_': at, 'magic': 70, 'quest_done': lambda id: True, 'worn': ['Staff of air'],
                    'items': {'law rune': 1, 'amulet of glory(4)': 1}})
    expect([hop['family'] for hop in stranded.payable_teleports(pack)]).to_equal(['spell', 'jewellery'])
    pack.magic = 1
    expect(len(stranded.payable_teleports(pack))).to_be(1)
    pack.magic = 70
    pack.quest_done = lambda id: False
    expect(len(stranded.payable_teleports(pack))).to_be(1)
    expect(stranded.payable_teleports(pack, inside=lambda tile: True)).to_equal([])
    pack.from_ = Tile(3100, 4000, 0)
    expect(stranded.payable_teleports(pack)).to_equal([])
    expect(escape.escape_teleports(pack)).to_equal([])


test('stranded ledgers expire per location and teleport eligibility respects runes, quests, skills and wilderness', stranded_routes)

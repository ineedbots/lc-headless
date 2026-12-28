"""December upstream quest decisions preserve local inventory and recovery contracts."""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile
from rs2004.quests.data import quest_record
from rs2004.quests.engine.queue import next_to_prepare, training_short
from rs2004.quests.engine.types import QuestSnapshot, QuestProgress
from rs2004.quests.types import PlayerState
from rs2004.quests.defs import sheepshearer, scorpcatcher, holygrail
from rs2004.quests.defs.fremenniktrials import bard
from rs2004.quests.defs.fremenniktrials.areas import FT_ID
from rs2004.quests.defs.familycrest import supplies as crest
import rs2004.quests.defs.legends.food_room as legends_room
from rs2004.quests.defs.legends.areas import LQ_ID, LQ_STAGE


def training_order():
    player = PlayerState(skill_levels={'crafting': 31, 'woodcutting': 36, 'smithing': 20, 'fletching': 1})
    expect(training_short(quest_record('zanaris'), player)).to_be(0)
    fresh = PlayerState()
    expect(training_short(quest_record('zanaris'), fresh)).to_be_greater_than(training_short(quest_record('desertrescue'), fresh))
    records = {id: quest_record(id) for id in ['zanaris', 'desertrescue', 'sheep', 'romeojuliet']}
    expect(next_to_prepare(['zanaris', 'desertrescue'], lambda id: records.get(id), fresh, lambda id: True)).to_be('desertrescue')
    expect(next_to_prepare(['missing', 'sheep', 'romeojuliet'], lambda id: records.get(id), fresh, lambda id: True)).to_be('sheep')
    expect(next_to_prepare(['sheep', 'romeojuliet'], lambda id: records.get(id), fresh, lambda id: id != 'sheep')).to_be('romeojuliet')
    expect(next_to_prepare(['missing', 'sheep'], lambda id: records.get(id), fresh, lambda id: False)).to_be_null()
    expect(training_short(quest_record('itgronigen'), fresh)).to_be(0)
    expect([r.skill for r in quest_record('tbwt').requirements.skills]).not_.to_contain('agility')
    expect([r.skill for r in quest_record('regicide').requirements.skills]).to_contain('crafting')


test('prepare the least training, keep queue ties and genuine skill gates', training_order)


def wool_routes():
    snap = QuestSnapshot(tile=Tile(2613, 3293), inv={}, no_progress=0, free_slots=28)
    step = sheepshearer.gather_balls(snap, 20)
    expect(step.kind).to_be('buy')
    expect(step.qty).to_be(20)
    expect(step.shop.npc).to_be('Aemad')
    snap.free_slots = 19
    expect(sheepshearer.gather_balls(snap, 20).kind).to_be('deposit')
    from rs2004.quests.exec.wool import buy_wool
    for fields in [{'tile': Tile(3200, 3260)}, {'tile': Tile(2600, 9700)}, {'tile': None},
                   {'no_progress': 1}, {'inv': {'wool': 1}}]:
        changed = snap.with_fields(fields)
        expect(buy_wool(changed, 20, sheepshearer.SITES.pen)).to_be_null()
    expect(buy_wool(snap, 0, sheepshearer.SITES.pen)).to_be_null()
    expect(sheepshearer.SITES.wheel_stand.level).to_be(1)


test('buy wool only while closer and productive, otherwise shear and spin locally', wool_routes)


def cage_space():
    snap = QuestSnapshot(journal='not_started', free_slots=0, inv_ids={})
    step = scorpcatcher.decide(snap)
    expect(step.kind).to_be('deposit')
    expect(step.room).to_be(1)
    snap.free_slots = 1
    expect(scorpcatcher.decide(snap).kind).to_be('talk')
    snap.journal = 'in_progress'
    snap.bank_known = True
    snap.bank_ids = {}
    snap.free_slots = 0
    expect(scorpcatcher.decide(snap).kind).to_be('deposit')


test('Thormac has room for both the first and replacement cage', cage_space)


def banked_lyre():
    for id, name in bard.LYRE_PARTS + [(FT_ID.PET_ROCK, 'Pet rock')]:
        snap = QuestSnapshot(inv_ids={}, bank_ids={id: 1, FT_ID.UNSTRUNG_LYRE: 1}, bank_known=True, free_slots=2)
        step = bard.banked_part_step(snap)
        expect(step.kind).to_be('withdraw')
        expect(step.items[0]['id']).to_be(id)
        expect(len(step.items)).to_be(1 if id in [FT_ID.LYRE, FT_ID.ENCHANTED_LYRE] else 2)
    snap = QuestSnapshot(inv_ids={FT_ID.GOLDEN_WOOL: 1}, bank_ids={FT_ID.GOLDEN_FLEECE: 1}, bank_known=True)
    expect(bard.banked_part_step(snap)).to_be_null()
    snap.inv_ids = {}
    snap.bank_ids = {}
    expect(bard.banked_part_step(snap)).to_be_null()
    snap.bank_ids = {FT_ID.GOLDEN_FLEECE: 1}
    snap.inv_ids = {99999: 1}
    snap.free_slots = 0
    expect(bard.banked_part_step(snap).kind).to_be('deposit')


test('Olaf resumes the most advanced banked lyre part before repeating Lalli', banked_lyre)


def mine_room():
    Scene()
    snap = QuestSnapshot(inv_ids={99999: 25, 1351: 1, 1271: 1, 995: 100}, inv={'clutter': 25},
                         worn_ids=set(), bank_known=True, free_slots=0, attack=50, mining=50)
    step = crest.gold_mine_room(snap, 2)
    expect(step.kind).to_be('deposit')
    expect(step.keep_ids).to_contain(crest.FC_ID.LAW_RUNE)
    expect(step.room).to_be_greater_than(2)
    snap.inv_ids = {crest.FC_ID.LAW_RUNE: 100, crest.FC_ID.CREST_FROM_CALEB: 27}
    expect(crest.gold_mine_room(snap, 2).kind).to_be('wait')
    snap.free_slots = 28
    expect(crest.gold_mine_room(snap, 2)).to_be_null()
    snap.free_slots = None
    expect(crest.gold_mine_room(snap, 2)).to_be_null()


test('make mine room before descent, retaining escape runes and stopping no-op deposits', mine_room)


def legends_food_space():
    snap = QuestSnapshot(inv_ids={LQ_ID.SOUL_RUNE: 2}, bank={'lobster': 20}, bank_known=True,
                         free_slots=0, stage=LQ_STAGE.DEFEATED_NEZI_FIRE)
    spy_on(legends_room, 'dress_for_combat', returns=None)
    step = legends_room.food_room(snap, 14)
    expect(step.kind).to_be('deposit')
    expect(step.keep_ids).not_.to_contain(LQ_ID.SOUL_RUNE)
    snap.stage = 1
    expect(legends_room.food_room(snap, 14)).to_be_null()
    snap.stage = LQ_STAGE.DEFEATED_NEZI_FIRE
    snap.bank = {}
    expect(legends_room.food_room(snap, 14)).to_be_null()
    snap.free_slots = 1
    expect(legends_room.food_room(snap, 14)).to_be_null()
    snap.free_slots = 0
    snap.bank_known = False
    expect(legends_room.food_room(snap, 14)).to_be_null()


test('Legends banks spent book supplies only when food is available and room is needed', legends_food_space)


def optional_escape_runes():
    from rs2004.quests.defs import lostcity
    from rs2004.traversal import traversal
    Scene()
    enabled = spy_on(traversal, 'teleports_enabled', returns=True)
    patch(lostcity, 'bank_teleport_spec', lambda name: {'requires': {'skills': [{'name': 'magic', 'level': 31}]}})
    patch(lostcity, 'bank_teleport_supplies', lambda name: [{'item': 'Earth rune', 'count': 1}, {'item': 'Air rune', 'count': 3}, {'item': 'Law rune', 'count': 1}])
    snap = QuestSnapshot(magic=40, bank_known=True, free_slots=3, inv={}, bank={'law rune': 2, 'air rune': 3, 'earth rune': 1})
    step = lostcity.source_teleport_runes(snap)
    expect(step.kind).to_be('withdraw')
    expect([item['name'].lower() for item in step.items]).to_contain('law rune')
    snap.inv = {'law rune': 1, 'air rune': 3, 'earth rune': 1}
    expect(lostcity.source_teleport_runes(snap)).to_be_null()
    snap.inv = {}
    snap.magic = 1
    expect(lostcity.source_teleport_runes(snap)).to_be_null()
    snap.magic = 40
    snap.free_slots = 0
    expect(lostcity.source_teleport_runes(snap)).to_be_null()
    snap.free_slots = 3
    snap.bank = {}
    expect(lostcity.source_teleport_runes(snap)).to_be_null()
    snap.bank_known = False
    expect(lostcity.source_teleport_runes(snap)).to_be_null()
    snap.bank_known = True
    enabled.mock_return_value(False)
    expect(lostcity.source_teleport_runes(snap)).to_be_null()


test('Lost City stocks only legal available escape runes within its existing slot budget', optional_escape_runes)


def grail_pickup_space():
    snap = QuestSnapshot(inv={}, bank={}, bank_known=True, free_slots=0)
    expect(holygrail.napkin_step(snap, 'Lobster').kind).to_be('deposit')
    snap.inv = {holygrail.ITEM.NAPKIN.lower(): 1, 'clutter': 27}
    expect(holygrail.whistle_step(snap, 2, 'Lobster').kind).to_be('deposit')
    snap.inv = {holygrail.ITEM.NAPKIN.lower(): 1, 'lobster': 27}
    expect(holygrail.whistle_step(snap, 2, 'Lobster').kind).to_be('custom')
    snap.free_slots = 2
    expect(holygrail.whistle_step(snap, 2, 'Lobster').kind).to_be('custom')


test('Grail banks spare clutter for pickups and keeps the final food-slot recovery local', grail_pickup_space)

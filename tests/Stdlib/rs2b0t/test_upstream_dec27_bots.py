"""Chicken camps, Hill Giant progress and completed Shield of Arrav peers."""

from rs2004.geometry import Tile
from rs2004.catalogs.chickens import CHICKEN_LOCATIONS, CHICKEN_LOCATION_OPTIONS, nearest_chicken_location, resolve_chicken_location
from rs2004.settings import SettingsBag
from bots.chicken_killer import ChickenKiller, parse_loot_terms, matches_loot_terms, DEFAULT_CHICKEN_LOOT
from bots.cow_killer import SETTINGS as COW_SETTINGS
from bots.hill_giant import HillGiant, Fight, is_hill_giant_name, melee_xp_total
from bots.aioquester.partnerships import PartnerCoordinator


def chicken_camps():
    expect(len(CHICKEN_LOCATIONS)).to_be(18)
    expect(len(CHICKEN_LOCATION_OPTIONS)).to_be(20)
    for camp in CHICKEN_LOCATIONS:
        expect(nearest_chicken_location(camp.anchor)).to_be(camp)
        expect(resolve_chicken_location(camp.name.upper(), Tile(0, 0))).to_be(camp)
        expect(resolve_chicken_location('Auto', camp.anchor)).to_be(camp)
    expect(resolve_chicken_location('Start tile', Tile(0, 0))).to_be_null()
    expect(resolve_chicken_location('missing', Tile(0, 0))).to_be_null()
    expect(COW_SETTINGS['location'].options).not_.to_contain('Lumbridge East Farm')
    terms = parse_loot_terms(' Bones | Feather || ')
    expect(terms).to_equal(['bones', 'feather'])
    expect(matches_loot_terms('Feather', parse_loot_terms(DEFAULT_CHICKEN_LOOT))).to_be(True)
    expect(matches_loot_terms(None, terms)).to_be(False)


test('all 18 chicken anchors resolve and singular Feather is default loot without replacing cow camps', chicken_camps)


def anchor_and_bank():
    scene = Scene(Tile(3230, 3298))
    bot = ChickenKiller()
    bot.settings = SettingsBag({'location': 'Auto'})
    bot.log = scene.log
    expect(bot.select_anchor(scene.at, None)).to_equal(scene.at)
    from bots import chicken_killer as module
    patch(module, 'bank_locations', lambda: [{'name': 'Varrock East', 'tile': {'x': 3253, 'z': 3420, 'level': 0}}])
    expect(bot.bank_destination()['name']).to_be('Varrock East')
    hinted = Tile(3018, 3289)
    expect(bot.select_anchor(scene.at, hinted)).to_equal(hinted)
    expect(bot.chicken_location.name).to_be('South Falador Farm')
    bot.settings = SettingsBag({'location': 'Start tile'})
    expect(bot.select_anchor(scene.at, None)).to_equal(scene.at)
    expect(bot.bank_destination()).to_be_null()


test('chicken recovery preserves its anchor and named banks follow its camp', anchor_and_bank)


def giant_names_and_rates():
    scene = Scene(Tile(3110, 9832))
    expect(is_hill_giant_name(' Hill GIANT ')).to_be(True)
    expect(is_hill_giant_name('Giant')).to_be(True)
    expect(is_hill_giant_name('Fire giant')).to_be(False)
    expect(is_hill_giant_name(None)).to_be(False)
    expect(melee_xp_total(lambda name: 100 if name == 'hitpoints' else 10)).to_be(30)
    bot = HillGiant()
    bot.spot = scene.at
    fight = Fight(bot)
    from rs2004.entities import npcs
    spy_on(npcs, 'all', impl=lambda: scene.npcs)
    for name in ['Giant', 'Hill Giant']:
        scene.npcs = []
        npc = scene.npc(name, ['Attack'])
        expect(fight.living_target()).to_be(npc)
        expect(fight.by_index(npc.index)).to_be(npc)
    expect(bot.grind_targets()).to_equal(['giant', 'hill giant'])
    from bots import hill_giant as module
    spy_on(module.time, 'time', returns=120)
    bot.started_at = 0
    bot.hp_xp_at_start = 0
    bot.melee_xp_at_start = 0
    bot.prayer_xp_at_start = 0
    bot.status = 'fighting'
    bot.kills = 1
    bot.looted = 0
    bot.buried = 0
    bot.trips = 0
    bot.food_name = 'Trout'
    bot.bury_bones = False
    report = bot.on_progress_report()
    expect('HP XP/hr' in report).to_be(True)
    expect('Melee XP/hr' in report).to_be(True)
    expect('Prayer XP/hr' in report).to_be(False)
    bot.bury_bones = True
    expect('Prayer XP/hr' in bot.on_progress_report()).to_be(True)


test('both hill giant names are tracked and prayer rates appear only while burying', giant_names_and_rates)


def peer(name, session, complete=False):
    return {'name': name, 'session': session, 'world': '1', 'started_at': 0, 'gang': 'phoenix',
            'available': True, 'trade_active': False, 'active_quest': None, 'claims': {}, 'overrides': {},
            'quests': {'blackarmgang': {'eligible': False, 'queued': False, 'complete': complete}}}


def completed_arrav_peer():
    coordinator = PartnerCoordinator('self', {'blackarmgang': 'Old_Partner', 'hero': 'Old Partner'})
    coordinator.receive(peer('Old Partner', 'old', True), 0)
    expect(coordinator.named_partner_done('blackarmgang')).to_be(True)
    expect(coordinator.named('blackarmgang')).to_be('')
    expect(coordinator.named('hero')).to_be('Old Partner')
    snapshot = peer('Self', 'ignored')
    coordinator.update(snapshot, 20000)
    expect(coordinator.partner('blackarmgang')).to_be('')
    expect(coordinator.named_partner_done('blackarmgang')).to_be(True)
    expect(coordinator.current['overrides']['blackarmgang']).to_be('')
    coordinator.receive({'quests': {}}, 20000)
    expect(coordinator.named_partner_done('hero')).to_be(False)


test('Arrav completion outlives heartbeat expiry and clears only that named quest partner', completed_arrav_peer)

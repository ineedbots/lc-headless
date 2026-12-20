"""Quest supply plans from rs2b0t's AIOQuester/supplyProducers.ts (MIT, see thirdparty/rs2b0t)."""

from bots.account_leveler.record import Record
from bots.account_leveler.combat import combat_plan
from bots.account_leveler.types import stock_of
from bots.brimhaven_agility import ARENA_ENTRANCE, TICKET_NAME, TRIP_COINS
from rs2004.catalogs.thieving import STAND
from rs2004.geometry import Tile

__all__ = ['quest_supply_producer']

def quest_supply_producer(s, need, memory, random, reserved=None):
    from bots.account_leveler.methods import activity, banked, tool
    from bots.account_leveler.equipment import gathering_tool
    from rs2004.quests.defs.observatory.areas import OBS_TILE
    from rs2004.quests.defs.fishingcontest.areas import FC_TILE
    _case1 = need.item.lower()
    glass = {'unpowered orb': ['Glassblowing pipe', 'Molten glass'], 'molten glass': ['Bucket of sand', 'Soda ash'], 'soda ash': ['Seaweed']}
    if _case1 in glass:
        plan = activity('supplies', 'quest-glass-' + _case1, 'QuestGlassSupply', Record({'item': need.item}), [tool(item) for item in glass[_case1]])
        plan.output = Record({'item': need.item, 'count': stock_of(s, need.item) + 1})
        return plan
    if _case1 == 'prayer potion(4)':
        from bots.aioquester.decant_prayer import decant_prayer_plan
        return decant_prayer_plan(s, need, reserved or [])
    if _case1 == 'prayer potion(3)':
        missing = need.count - stock_of(s, need.item)
        unfinished = min(missing, stock_of(s, '#99'))
        herbs = missing - unfinished
        needs = ([banked('Ranarr weed', herbs), banked('Vial of water', herbs)] if herbs > 0 else []) + ([Record({'item': 'Unfinished potion', 'id': 99, 'count': unfinished})] if unfinished else []) + [banked('Snape grass', missing)]
        plan = activity('herblore', 'quest-prayer-potions', 'PotionMaker', Record({'herb': 'Ranarr weed', 'secondary': 'Snape grass', 'output_id': 139, 'output_count': need.count}), needs)
        plan.output = Record({'item': need.item, 'count': need.count})
        return plan
    if _case1 == 'snape grass':
        plan = activity('supplies', 'quest-snape-grass', 'HerbloreSecondaries', Record({'secondary': 'Snape grass', 'food_withdraw': 0}))
        plan.output = Record({'item': 'Snape grass', 'count': need.count})
        return plan
    if _case1 == 'gold bar':
        plan = activity('smithing', 'quest-gold-bar', 'SmelterBot', Record({'bar': 'Gold'}), [banked('Gold ore', need.count - stock_of(s, need.item))])
        plan.travel = Tile(3269, 3167, 0)
        plan.output = Record({'item': 'Gold bar', 'count': need.count})
        return plan
    if _case1 == 'gold ore':
        plan = activity('mining', 'quest-gold-ore', 'Miner', Record({'rocks': ['Gold'], 'location': 'North Brimhaven Mine', 'withdraw_coins': 60, 'bank': True, 'tool_acquire': 'Off', 'forgetful_bank': False}), [gathering_tool(s, 'pickaxe'), Record({'item': 'Coins', 'count': 60, 'carry': 60})])
        plan.output = Record({'item': 'Gold ore', 'count': need.count})
        return plan
    if _case1 in ['glassblowing pipe', 'bucket of sand', 'spade', 'lockpick']:
        locations = {'glassblowing pipe': Tile(2652, 3454, 0), 'bucket of sand': OBS_TILE.SAND_SPAWN, 'spade': FC_TILE.SPADE_ARDOUGNE, 'lockpick': Tile(2615, 9571, 0)}
        plan = activity('supplies', 'quest-ground-' + _case1.replace(' ', '-'), 'QuestGroundSupply', Record({'item': need.item}))
        plan.travel = locations[_case1]
        plan.output = Record({'item': need.item, 'count': need.count})
        if _case1 == 'lockpick':
            from bots.account_leveler.combat import food_for
            plan.food = food_for(s, 6)
            plan.needs = [tool('Knife'), Record({'item': plan.food, 'count': 6, 'carry': 6})]
        return plan
    if _case1 == 'agility potion(3)':
        missing = need.count - stock_of(s, need.item)
        unfinished = min(missing, stock_of(s, '#3002'))
        herbs = missing - unfinished
        return Record({
            'id': 'quest-agility-potions',
            'label': 'Brew Agility potions',
            'objective': 'herblore',
            'script': 'PotionMaker',
            'settings': Record({'herb': 'Toadflax', 'secondary': "Toad's legs", 'output_id': 3034, 'output_count': need.count}),
            'output': Record({'item': need.item, 'count': need.count}),
            'needs': list(([
            Record({'item': 'Toadflax', 'count': herbs, 'carry': 0}),
            Record({'item': 'Vial of water', 'count': herbs, 'carry': 0}),
        ] if herbs > 0 else [])) + list(([Record({'item': 'Unfinished potion', 'id': 3002, 'count': unfinished, 'carry': 0})] if unfinished > 0 else [])) + [Record({'item': "Toad's legs", 'count': missing, 'carry': 0})],
        })
    elif _case1 == 'toadflax':
        tickets = (need.count - stock_of(s, 'Toadflax')) * 3
        return Record({
            'id': 'quest-toadflax',
            'label': 'Trade Brimhaven tickets for Toadflax',
            'objective': 'supplies',
            'script': 'QuestToadflax',
            'settings': Record({}),
            'travel': Tile.from_tile(ARENA_ENTRANCE),
            'output': Record({'item': 'Toadflax', 'count': need.count}),
            'needs': [
            Record({'item': TICKET_NAME, 'count': tickets, 'carry': tickets}),
            Record({'item': 'Coins', 'count': 60, 'carry': 60}),
        ],
        })
    elif _case1 == 'agility arena ticket':
        return Record({
            'id': 'quest-arena-tickets',
            'label': 'Earn Brimhaven Agility tickets',
            'objective': 'agility',
            'script': 'QuestArenaTickets',
            'settings': Record({
            'count': need.count,
            'food': 'Lobster',
            'food_withdraw': 12,
            'bank_at_tickets': need.count,
            'steal_restock': False,
        }),
            'food': 'Lobster',
            'output': Record({'item': TICKET_NAME, 'count': need.count}),
            'needs': [
            Record({'item': 'Coins', 'count': TRIP_COINS, 'carry': TRIP_COINS}),
            Record({'item': 'Lobster', 'count': 12, 'carry': 12}),
        ],
        })
    elif _case1 == "toad's legs":
        return Record({
            'id': 'quest-toad-legs',
            'label': 'Gather swamp toad legs',
            'objective': 'supplies',
            'script': 'HerbloreSecondaries',
            'settings': Record({'secondary': "Toad's legs", 'food_withdraw': 0}),
            'needs': [],
            'output': Record({'item': "Toad's legs", 'count': need.count}),
        })
    elif _case1 == 'cake':
        return Record({
            'id': 'quest-cakes',
            'label': 'Steal quest cakes',
            'objective': 'thieving',
            'script': 'QuestCakeSupply',
            'settings': Record({'count': need.count}),
            'needs': [],
            'travel': STAND,
            'output': Record({'item': 'Cake', 'count': need.count}),
        })
    elif _case1 == 'seaweed':
        return Record({
            'id': 'quest-seaweed',
            'label': 'Gather coastal seaweed',
            'objective': 'supplies',
            'script': 'QuestGroundSupply',
            'settings': Record({'item': 'Seaweed'}),
            'needs': [],
            'travel': Tile(2708, 3728, 0),
            'output': Record({'item': 'Seaweed', 'count': need.count}),
        })
    elif _case1 == 'bat bones':
        owned = Record(s._fields)
        owned.prefer_owned_melee = True
        plan = combat_plan(owned, 'attack', memory, random)
        if not plan:
            return None
        tile = Tile(2589, 3478, 0)
        _merged2 = {}
        for _k, _v in (plan.settings._fields if isinstance(plan.settings, Record) else plan.settings).items():
            _merged2[_k] = _v
        for _k, _v in {
            'target': 'Giant bat',
            'coordinates': tile,
            'loot': ['Bat bones'],
            'bury_bones': False,
            'bury_big_bones': False,
        }.items():
            _merged2[_k] = _v
        _merged3 = {}
        for _k, _v in (plan._fields if isinstance(plan, Record) else plan).items():
            _merged3[_k] = _v
        for _k, _v in {
            'id': 'quest-bat-bones',
            'label': 'Gather Giant bat bones',
            'travel': tile,
            'output': Record({'item': 'Bat bones', 'count': need.count}),
            'settings': Record(_merged2),
        }.items():
            _merged3[_k] = _v
        return Record(_merged3)
    else:
        return None

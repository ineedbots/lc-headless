"""Constants and area helpers for In Search of the Myreque.

Sources: Server/content/scripts/quests/quest_routequest/scripts/*.rs2,
Server/content/scripts/quests/quest_routequest/configs/quest_routequest.constant,
Server/content/maps/m54_53.jm2, m54_54.jm2, m54_153.jm2, m55_51.jm2 and
274bot/crates/script/paths/289/routequest.json (MIT).
"""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile

__all__ = [
    'RQ_QUEST', 'RQ_STAGE', 'RQ_ID', 'RQ_NAME', 'RQ_NPC_ID', 'RQ_LOC_ID', 'RQ_TILE',
    'MEMBERS', 'FOODS', 'in_hollows_box', 'in_hollows_surface', 'in_cave_region',
    'in_hideout_pre', 'in_hideout_post', 'in_hideout', 'can_bank_at',
]

RQ_QUEST = 'In Search of the Myreque'

RQ_STAGE = Record({
    'NOT_STARTED': 0,
    'STARTED': 5,
    'SPOKE_TO_BOATMAN': 10,
    'BOATMAN_AGREED': 15,
    'BOATMAN_REPAIRED': 20,
    'ENTERED_HOLLOWS': 25,
    'FOUND_GUARD': 52,
    'ANSWERED_QUESTIONS': 55,
    'ENTERED_UNDERGROUND': 60,
    'INTRODUCED_VELIAF': 65,
    'ENTER_CUTSCENE': 70,
    'AMBUSH': 80,
    'SAVED_MYREQUE': 85,
    'TOLD_EXIT_ROUTE': 90,
    'DISCOVERED_WALL': 95,
    'FOUND_EXIT': 97,
    'SPOKE_TO_STRANGER': 100,
    'COMPLETE': 105,
})

RQ_ID = Record({
    'COINS': 995,
    'STEEL_LONGSWORD': 1295,
    'STEEL_SWORD': 1281,
    'STEEL_DAGGER': 1207,
    'STEEL_MACE': 1424,
    'STEEL_WARHAMMER': 1339,
    'WOODPLANK': 960,
    'NAILS': 1539,
    'HAMMER': 2347,
    'DRUID_POUCH': 2958,
    'DRUID_POUCH_EMPTY': 2957,
    'MORT_MYRE_FUNGI': 2970,
})

RQ_NAME = Record({
    'COINS': 'Coins',
    'STEEL_LONGSWORD': 'Steel longsword',
    'STEEL_SWORD': 'Steel sword',
    'STEEL_DAGGER': 'Steel dagger',
    'STEEL_MACE': 'Steel mace',
    'STEEL_WARHAMMER': 'Steel warhammer',
    'WOODPLANK': 'Plank',
    'NAILS': 'Steel nails',
    'HAMMER': 'Hammer',
    'DRUID_POUCH': 'Druid pouch',
    'DRUID_POUCH_EMPTY': 'Druid pouch',
    'MORT_MYRE_FUNGI': 'Mort myre fungi',
})

RQ_NPC_ID = Record({
    'VANSTROM_SITTING': 1577,
    'STRANGER': 1576,
    'CYREG': 1567,
    'CURPILE': 1568,
    'VELIAF': 1569,
    'SANI': 1570,
    'HAROLD': 1571,
    'RADIGAD': 1572,
    'POLMAFI': 1573,
    'IVAN': 1574,
    'HELLHOUND': 1575,
})

RQ_LOC_ID = Record({
    'ROWBOAT': 5051,
    'PALM': 5005,
    'BRIDGE': 5002,
    'BROKEN_BRIDGE': 5003,
    'HIDEOUT_ENTRANCE': 5061,
    'STALAGMITE': 5050,
    'CAVE_TUNNEL': 5046,
    'FALSE_WALL': 5052,
    'LADDER': 5054,
})

RQ_TILE = Record({
    # Surface: Canifis, Hair of the Dog Inn.
    'VANSTROM': Tile(3503, 3477, 0),
    'STRANGER': Tile(3503, 3477, 0),
    # Mort'ton boatman and the swamp boat.
    'CYREG': Tile(3522, 3284, 0),
    'BOAT': Tile(3523, 3284, 0),
    'BOAT_ARRIVAL': Tile(3498, 3380, 0),
    # Hollows rope bridge.
    'SOUTH_TREE': Tile(3502, 3426, 0),
    'BRIDGE_START': Tile(3502, 3427, 0),
    'BRIDGE_RUNG_1': Tile(3502, 3428, 0),
    'BRIDGE_RUNG_2': Tile(3502, 3429, 0),
    'BRIDGE_RUNG_3': Tile(3502, 3430, 0),
    'NORTH_TREE': Tile(3502, 3431, 0),
    'BRIDGE_EXIT': Tile(3503, 3431, 0),
    'CURPILE': Tile(3508, 3440, 0),
    'HIDEOUT_DOOR': Tile(3509, 3447, 0),
    # Underground entry (plane 0) and the pre-ambush hideout copy (plane 3).
    'CAVE_ENTRY': Tile(3500, 9811, 0),
    'STALAGMITE': Tile(3492, 9824, 0),
    'HIDEOUT_PRE_LANDING': Tile(3505, 9832, 3),
    'VELIAF_PRE': Tile(3506, 9838, 3),
    'SANI_PRE': Tile(3508, 9837, 3),
    'HAROLD_PRE': Tile(3504, 9837, 3),
    'RADIGAD_PRE': Tile(3509, 9831, 3),
    'POLMAFI_PRE': Tile(3514, 9838, 3),
    'IVAN_PRE': Tile(3513, 9843, 3),
    # Post-ambush hideout copy and exit (plane 0).
    'HIDEOUT_POST_LANDING': Tile(3505, 9832, 0),
    'VELIAF_POST': Tile(3506, 9838, 0),
    'HELLHOUND': Tile(3506, 9834, 0),
    'HIDEOUT_EXIT': Tile(3505, 9831, 0),
    'CAVE_LANDING': Tile(3491, 9824, 0),
    'FALSE_WALL': Tile(3480, 9837, 0),
    'BASEMENT_LADDER': Tile(3477, 9846, 0),
    'SURFACE_LADDER_LANDING': Tile(3494, 3464, 0),
})

# The five Myreque members Veliaf asks the player to introduce themselves to.
MEMBERS = [
    Record({'key': 'sani', 'name': 'Sani Piliu', 'id': RQ_NPC_ID.SANI, 'anchor': RQ_TILE.SANI_PRE}),
    Record({'key': 'harold', 'name': 'Harold Evans', 'id': RQ_NPC_ID.HAROLD, 'anchor': RQ_TILE.HAROLD_PRE}),
    Record({'key': 'radigad', 'name': 'Radigad Ponfit', 'id': RQ_NPC_ID.RADIGAD, 'anchor': RQ_TILE.RADIGAD_PRE}),
    Record({'key': 'polmafi', 'name': 'Polmafi Ferdygris', 'id': RQ_NPC_ID.POLMAFI, 'anchor': RQ_TILE.POLMAFI_PRE}),
    Record({'key': 'ivan', 'name': 'Ivan Strom', 'id': RQ_NPC_ID.IVAN, 'anchor': RQ_TILE.IVAN_PRE}),
]

# Best first; the module withdraws whatever the bank actually holds among these.
FOODS = ['Shark', 'Swordfish', 'Lobster', 'Tuna', 'Salmon', 'Trout']


def in_hollows_box(t):
    """The reference spec's Hollows box (arrival and guard area)."""
    return not not t and t.level == 0 and t.x >= 3456 and t.x <= 3519 and t.z >= 3328 and t.z <= 3391


def in_hollows_surface(t):
    """The Hollows surface, including the rope-bridge trees north of the arrival box."""
    return not not t and t.level == 0 and t.x >= 3450 and t.x <= 3525 and t.z >= 3328 and t.z <= 3445


def in_cave_region(t):
    """The Morytania underground copies of the Hollows cave (plane 0) and hideout (plane 3)."""
    return not not t and t.z >= 9700 and t.z <= 9900 and (t.level == 0 or t.level == 3)


def in_hideout_pre(t):
    """The pre-ambush hideout room on plane 3, where the five members stand."""
    return not not t and t.level == 3 and t.x >= 3496 and t.x <= 3520 and t.z >= 9828 and t.z <= 9855


def in_hideout_post(t):
    """The post-cutscene hideout room on plane 0, where Veliaf and the hell hound are."""
    return not not t and t.level == 0 and t.x >= 3496 and t.x <= 3520 and t.z >= 9828 and t.z <= 9855


def in_hideout(t):
    return in_hideout_pre(t) or in_hideout_post(t)


def can_bank_at(t):
    """Surface outside Hollows and the scripted caves: a bank walk can start from here."""
    if not t:
        return False
    if t.level != 0:
        return False
    if in_hollows_surface(t) or in_cave_region(t):
        return False
    return True

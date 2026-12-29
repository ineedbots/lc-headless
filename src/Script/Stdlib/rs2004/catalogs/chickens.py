"""Chicken camps from rs2b0t's chickenLocations.ts, 2ced1337 (MIT, see thirdparty/rs2b0t).
Spawn counts describe upstream revision-289-era surface data, excluding Tutorial Island.
"""

from rs2004.catalogs.record import Record
from rs2004.geometry import Tile

_ROWS = [
    ('Lumbridge East Farm', 3230, 3298, 9, 'Varrock East'),
    ('South Falador Farm', 3018, 3289, 6, 'Falador East'),
    ('Lumbridge West Farm', 3188, 3278, 5, 'Draynor'),
    ("Champions' Guild", 3197, 3353, 5, 'Varrock West'),
    ('Entrana', 2850, 3371, 6, None),
    ('Ardougne / Witchaven farm', 2692, 3274, 4, 'Ardougne East'),
    ('Ranging Guild entrance', 2651, 3442, 4, 'Seers'),
    ('Rellekka', 2680, 3664, 4, None),
    ('Sinclair Mansion', 2736, 3560, 3, 'Seers'),
    ("West of Warriors' Guild", 2818, 3560, 4, 'Seers'),
    ('Barbarian Agility Course', 2553, 3564, 3, None),
    ('Miscellania Castle Courtyard', 2514, 3863, 4, None),
    ('Miscellania Blacksmith', 2542, 3893, 4, None),
    ('Etceteria Castle Courtyard', 2603, 3873, 4, None),
    ('North of Etceteria Castle', 2614, 3898, 3, None),
    ('Tai Bwo Wannai west', 2784, 3062, 2, None),
    ('Tai Bwo Wannai east', 2806, 3065, 2, None),
    ('Tyras Camp', 2185, 3152, 3, None),
]
CHICKEN_LOCATIONS = [Record({'name': name, 'anchor': Tile(x, z, 0), 'spawn_count': count, 'bank_name': bank})
                     for name, x, z, count, bank in _ROWS]
CHICKEN_LOCATION_OPTIONS = ['Auto'] + [location.name for location in CHICKEN_LOCATIONS] + ['Start tile']


def nearest_chicken_location(tile):
    return min(CHICKEN_LOCATIONS, key=lambda location: location.anchor.distance_to(tile))


def resolve_chicken_location(setting, start):
    normalized = setting.strip().lower()
    if normalized == 'auto':
        return nearest_chicken_location(start)
    return ([location for location in CHICKEN_LOCATIONS if location.name.lower() == normalized] or [None])[0]

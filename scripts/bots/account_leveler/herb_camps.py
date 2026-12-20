"""Herb drop camps from rs2b0t 8210032 AccountLeveler/herbCamps.json (MIT)."""

from bots.account_leveler.record import Record

HERB_CAMPS = [
    Record({'id': 'lumbridge-men', 'region': 'lumbridge', 'target': 'Man', 'x': 3221, 'z': 3219, 'hp': 10, 'offence': 1, 'defence': 1, 'herb_priority': 0, 'npc_ids': [1, 2, 3], 'herbs': True}),
    Record({'id': 'edgeville-men', 'region': 'edgeville', 'target': 'Man', 'x': 3097, 'z': 3508, 'hp': 10, 'offence': 1, 'defence': 1, 'herb_priority': 0, 'npc_ids': [1, 2, 3], 'herbs': True}),
    Record({'id': 'ardougne-farmer', 'region': 'ardougne', 'target': 'Farmer', 'x': 2645, 'z': 3367, 'hp': 15, 'offence': 10, 'defence': 10, 'herb_priority': 1, 'npc_ids': [7], 'herbs': True}),
    Record({'id': 'taverley-surface-druids', 'region': 'taverley', 'target': 'Druid', 'x': 2895, 'z': 3438, 'hp': 35, 'offence': 30, 'defence': 30, 'herb_priority': 1, 'npc_ids': [14], 'herbs': True}),
    Record({'id': 'varrock-square-women', 'region': 'varrock', 'target': 'Woman', 'x': 3223, 'z': 3401, 'hp': 10, 'offence': 1, 'defence': 1, 'herb_priority': 0, 'npc_ids': [4, 5, 6], 'herbs': True}),
    Record({'id': 'rimmington-hobgoblins', 'region': 'rimmington', 'target': 'Hobgoblin', 'x': 2917, 'z': 3268, 'hp': 27, 'offence': 20, 'defence': 20, 'min_combat': 35, 'training_tier': 3, 'herb_priority': 2, 'npc_ids': [122], 'ranged': {'level': 40, 'defence': 35, 'hp': 40}, 'herbs': True}),
    Record({'id': 'yanille-giants', 'region': 'yanille', 'target': 'Giant', 'x': 2547, 'z': 3146, 'hp': 28, 'offence': 20, 'defence': 20, 'min_combat': 35, 'training_tier': 3, 'herb_priority': 2, 'npc_ids': [117], 'herbs': True}),
    Record({'id': 'ardougne-moss-giants', 'region': 'ardougne', 'target': 'Moss giant', 'x': 2553, 'z': 3405, 'hp': 35, 'offence': 30, 'defence': 30, 'min_combat': 40, 'training_tier': 3, 'herb_priority': 2, 'npc_ids': [112], 'ranged': {'level': 50, 'defence': 45, 'hp': 50}, 'herbs': True}),
]

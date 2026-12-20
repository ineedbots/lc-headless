"""Dragon-hunt armour from rs2b0t 8210032 redArmour/huntArmour (MIT)."""

from rs2004.catalogs import item_db, is_food_item
from rs2004.catalogs.record import Record

_SHAPES = [('hat', [['full_helm'], ['med_helm']]), ('torso', [['platebody'], ['chainbody']]), ('legs', [['platelegs', 'plateskirt']])]
_ARMOUR = []
for slot, shapes in _SHAPES:
    pieces = []
    for metal, level in [('rune', 40), ('adamant', 30)]:
        for group in shapes:
            bases = [metal + '_' + shape for shape in group]
            plain = [item for item in item_db() if item.obj in bases]
            variants = []
            for candidate in item_db():
                if any([candidate.obj.startswith(base + '_') for base in bases]):
                    variants.append(candidate)
            for item in plain + variants:
                pieces.append(Record({'id': item.id, 'name': item.name, 'level': level, 'needs_quest': 'rune_platebody' in bases, 'plain': item.obj in bases}))
    _ARMOUR.append(Record({'slot': slot, 'pieces': pieces}))
_SLOTS = {}
for group in _ARMOUR:
    for piece in group.pieces:
        _SLOTS[piece.id] = group.slot


def armour_groups(defence, dragon_slayer):
    groups = []
    for group in _ARMOUR:
        candidates = [piece for piece in group.pieces if defence >= piece.level and (not piece.needs_quest or dragon_slayer)]
        groups.append(Record({'slot': group.slot, 'candidates': candidates}))
    return groups


def wearing_hunt_armour():
    slots = set([_SLOTS.get(item.id, '') for item in equipment.items()])
    return all([slot in slots for slot in ['hat', 'torso', 'legs']])


def prepare_hunt_armour(food, log):
    ready = yield from bank.wait_ready()
    if not ready:
        return Record({'status': 'failed', 'reason': 'The bank snapshot did not load.'})
    ready = yield from bank.backpack_ready(log=log)
    if not ready:
        return Record({'status': 'failed', 'reason': 'The backpack view did not load.'})
    groups = armour_groups(skills.level('defence'), quests.status('Dragon Slayer') == 'complete')
    if any([not group.candidates for group in groups]):
        return Record({'status': 'failed', 'reason': 'The dragon armour kit requires at least 30 Defence for adamant.'})
    owned = set([item.id for item in equipment.items() + inventory.items() + bank.items() if item.count > 0])
    kit = []
    for group in groups:
        piece = ([candidate for candidate in group.candidates if candidate.id in owned] or [None])[0]
        if piece:
            kit.append(piece)
    if len(kit) != len(groups):
        return Record({'status': 'missing', 'groups': groups, 'reason': 'Stock adamant or rune head, torso and leg armour for the red-dragon hunt.'})
    worn = set([item.id for item in equipment.items()])
    changes = [piece for piece in kit if piece.id not in worn]
    withdraw = [piece for piece in changes if inventory.count_by_id(piece.id) == 0]
    if inventory.free() < len(withdraw):
        yield from bank.deposit_all_matching(lambda name, item_id: is_food_item(name, food))
    for piece in withdraw:
        if not bank.withdraw_by_id(piece.id, 'Withdraw-1'):
            return Record({'status': 'failed', 'reason': 'Could not withdraw ' + piece.name})
        arrived = yield from execution.delay_until(lambda: inventory.count_by_id(piece.id) > 0, 3000)
        if not arrived:
            return Record({'status': 'failed', 'reason': 'Withdrawal did not arrive: ' + piece.name})
    for piece in changes:
        equipped = yield from equipment.equip_by_id(piece.id)
        if not equipped or not any([item.id == piece.id for item in equipment.items()]):
            return Record({'status': 'failed', 'reason': 'Could not equip ' + piece.name})
        log('Equipped ' + piece.name + ' for the dragon hunt.')
    if changes:
        opened = yield from bank.open_nearest()
        if not opened:
            return Record({'status': 'failed', 'reason': 'Could not reopen the bank after equipping dragon armour.'})
    return Record({'status': 'ready', 'changed': bool(changes), 'kit': kit})

"""Level-aware quest tools from rs2b0t's api/ai/quests/pickaxe.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.bank import bank
from rs2004.catalogs.tools import PICKAXES
from rs2004.catalogs.record import Record
from rs2004.game import skills
from rs2004.items import equipment, inventory

quest_pickaxes = PICKAXES


def _choose(mining, attack, carried, banked):
    for pickaxe in quest_pickaxes:
        if pickaxe.level > mining or pickaxe.attack_level > attack:
            continue
        held = carried(pickaxe)
        if held or banked(pickaxe):
            return Record({'name': pickaxe.name, 'id': pickaxe.id, 'level': pickaxe.level,
                           'attack_level': pickaxe.attack_level, 'carried': bool(held)})
    return None


def quest_pickaxe(snap, mining=None, wield=False, carried_only=False):
    mining_level = mining if mining is not None else getattr(snap, 'mining', None)
    if mining_level is None:
        mining_level = skills.effective('mining')
    attack = (snap.attack if snap.attack is not None else skills.level('attack')) if wield else float('inf')

    def carried(pickaxe):
        pack = snap.inv_ids.get(pickaxe.id, 0) if snap.inv_ids is not None else snap.inv.get(pickaxe.name.lower(), 0)
        worn = pickaxe.id in snap.worn_ids if snap.worn_ids is not None else pickaxe.name.lower() in snap.worn
        return pack > 0 or worn

    def banked(pickaxe):
        if carried_only or not snap.bank_known:
            return False
        return (snap.bank_ids.get(pickaxe.id, 0) if snap.bank_ids is not None else (snap.bank or {}).get(pickaxe.name.lower(), 0)) > 0

    return _choose(max(1, mining_level), max(1, attack), carried, banked)


def live_quest_pickaxe(wield=False, carried_only=False):
    return _choose(max(1, skills.effective('mining')), max(1, skills.level('attack')) if wield else float('inf'),
                   lambda pickaxe: inventory.count_by_id(pickaxe.id) > 0 or equipment.contains(pickaxe.name),
                   lambda pickaxe: not carried_only and bank.ready() and bank.count_by_id(pickaxe.id) > 0)

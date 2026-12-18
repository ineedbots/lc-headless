"""Ported from rs2b0t's src/bot/api/ai/quests/defs/shilo/finds.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record
from rs2004.quests.defs.shilo.areas import SV_ITEM, SV_TILE
from rs2004.quests.defs.shilo.supplies import banked, food_names, held, scan_bank, withdraw_from
from rs2004.quests.engine.types import has_flag
from rs2004.quests.gear import quest_loadout

__all__ = ['AH_ZA_RHOON_FINDS', 'finds_wanted', 'banked_finds', 'room_for_finds', 'prepare_finds_trip']

# Why: quest_zombiequeen.rs2 gives each find only while `~obj_gettotal` (pack, bank and worn) counts none of it, so a banked copy turns the spot into "nothing here".
AH_ZA_RHOON_FINDS = Record({
    'TATTERED': Record({
    'item': SV_ITEM.TATTERED_SCROLL,
    'spot': 'the loose rocks',
    'counts': [SV_ITEM.TATTERED_SCROLL],
    'nothing': 'nothing here but an empty bookcase',
}),
    'CRUMPLED': Record({
    'item': SV_ITEM.CRUMPLED_SCROLL,
    'spot': 'the old sacks',
    'counts': [SV_ITEM.CRUMPLED_SCROLL],
    'nothing': 'find nothing in the sacks',
}),
    'CORPSE': Record({
    'item': SV_ITEM.ZADIMUS_CORPSE,
    'spot': 'the ancient gallows',
    'counts': [SV_ITEM.BONE_KEY, SV_ITEM.BONE_SHARD, SV_ITEM.ZADIMUS_CORPSE],
    'nothing': 'search but find nothing',
}),
})


def carried(snap, find):
    return any([held(snap, item.id) > 0 for item in find.counts])


def finds_wanted(snap):
    """The finds a trip into Ah Za Rhoon is still for: each unread scroll before the dolmen, and Zadimus until the corpse, shard or key is held."""
    TATTERED = AH_ZA_RHOON_FINDS.TATTERED
    CRUMPLED = AH_ZA_RHOON_FINDS.CRUMPLED
    CORPSE = AH_ZA_RHOON_FINDS.CORPSE
    wanted = []
    if not has_flag(snap.progress, 'pommel-taken'):
        if not has_flag(snap.progress, 'read-tattered') and not carried(snap, TATTERED):
            wanted.append(TATTERED)
        if not has_flag(snap.progress, 'read-crumpled') and not carried(snap, CRUMPLED):
            wanted.append(CRUMPLED)
    if not carried(snap, CORPSE):
        wanted.append(CORPSE)
    return wanted


def banked_finds(snap, wanted):
    """One withdrawal line per wanted find found in the bank, the furthest along of what its spot counts."""

    lines = []
    for find in wanted:
        for entry in find.counts:
            if banked(snap, entry.id) > 0:
                lines.append({'name': entry.name, 'id': entry.id, 'qty': 1})
                break
    return lines


# Why: each spot's `inv_add` drops a find a full pack cannot take on the floor, where `~obj_gettotal` no longer counts it, so the find is lost.
def room_for_finds(snap, finds):
    """A deposit of everything but the quest's items, the food and the loadout when the pack has fewer free slots than finds; null when that would bank nothing."""
    if finds == 0 or snap.free_slots is None or snap.free_slots >= finds:
        return None
    _v4 = (quest_loadout.current.carry if quest_loadout.current is not None else None)
    keep = set(list([item.name.lower() for item in [getattr(SV_ITEM, key) for key in SV_ITEM._fields]]) + list([name.lower() for name in food_names()]) + list([item.item.lower() for item in ((_v4 if _v4 is not None else []))]))
    # Why: a pack of nothing but kept items goes down as it is and eats a bite for room before each search, so this deposit can never loop.
    if not any([not (name in keep) for name in list(list(snap.inv.keys()))]):
        return None
    return Record({'kind': 'deposit', 'exact_keep': True, 'keep': list(keep), 'bank': SV_TILE.ARDOUGNE_BANK})


def prepare_finds_trip(snap, in_caves):
    """Before a trip down: room for every find, then whatever of them is banked; null once the trip can go."""
    wanted = finds_wanted(snap)
    if len(wanted) == 0:
        return None
    # Why: inside the caves a bank visit is a climb out, so only a find known to be banked is worth one.
    if not in_caves:
        room = room_for_finds(snap, len(wanted))
        if room:
            return room
        if not snap.bank_known:
            return scan_bank()
    draw = banked_finds(snap, wanted)
    return (withdraw_from(draw) if len(draw) > 0 else None)

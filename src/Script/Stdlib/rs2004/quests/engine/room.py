"""Ported from rs2b0t's src/bot/api/ai/quests/engine/room.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record
from rs2004.quests.engine.types import held_id

__all__ = ['ROOM_FOOD_FLOOR', 'NO_ROOM', 'UNBANKABLE_IDS', 'pack_holdings', 'describe_trims', 'plan_room_trims', 'withdraw_slots', 'room_deposit_frees', 'shed_all_but', 'pack_holders', 'pack_signature', 'RoomNotes']

ROOM_FOOD_FLOOR = 5
PACK_SLOTS = 28
COINS_ID = 995
NO_ROOM = 'no room in the pack'
# Why: the bank refuses a bloated toad, so a deposit that counts it as junk asks for the same deposit forever.
UNBANKABLE_IDS = set([2875])


def pack_holdings(items):
    out = {}
    for item in items:
        if item.count <= 0:
            continue
        _v1 = out.get(item.id)
        held = (_v1 if _v1 is not None else Record({'count': 0, 'slots': 0}))
        out[item.id] = Record({'count': held.count + item.count, 'slots': held.slots + 1})
    return out


def describe_trims(trims):
    return ', '.join([str(t.held - t.keep) + ' ' + (t.name or 'obj ' + str(t.id)) + ' (keeping ' + str(t.keep) + ')' for t in trims])


def cap_map(keep):
    return {_k: _v for _k, _v in [[cap.id, cap.qty] for cap in ((keep.caps if keep.caps is not None else []))]}


def plan_room_trims(pack, short, keep, kit_need=None, name=None):
    """The kept items to bank so `short` more slots come free: every copy over a cap first, then food above the floor, worst first and only as far as still needed. A trim never takes an id below `kitNeed`, and a capped stack frees its slot only when all of it is banked."""
    if kit_need is None:
        kit_need = {}
    if name is None:
        name = lambda *_args: ''
    caps = cap_map(keep)
    foods = (keep.foods if keep.foods is not None else [])
    if short <= 0 or (len(caps) == 0 and len(foods) == 0):
        return []
    is_food = set(foods)
    out = []
    freed = 0
    for id in sorted(list(caps.keys())):
        if (id in is_food):
            continue
        _v2 = pack.get(id)
        held = (_v2 if _v2 is not None else Record({'count': 0, 'slots': 0}))
        _v3 = caps.get(id)
        _v4 = kit_need.get(id)
        kept = max((_v3 if _v3 is not None else 0), (_v4 if _v4 is not None else 0), 0)
        if held.count <= kept:
            continue
        free = (held.count - kept if held.slots >= held.count else (held.slots if kept == 0 else 0))
        if free <= 0:
            continue
        out.append(Record({'id': id, 'name': name(id), 'held': held.count, 'keep': kept, 'freed': free}))
        freed += free
    if freed >= short or len(foods) == 0:
        return out
    floor = (keep.food_floor if keep.food_floor and keep.food_floor > 0 else ROOM_FOOD_FLOOR)

    spare = sum([pack[id].count for id in foods if id in pack and pack[id].slots >= pack[id].count]) - floor
    for id in reversed(foods):
        if spare <= 0 or freed >= short:
            break
        held = pack.get(id)
        # Why: a noted stack of food frees no slot copy by copy.
        if not held or held.count == 0 or held.slots < held.count:
            continue
        _v10 = kit_need.get(id)
        _v11 = caps.get(id)
        least = max((_v10 if _v10 is not None else 0), (_v11 if _v11 is not None else 0))
        take = min(held.count - least, spare, short - freed)
        if take <= 0:
            continue
        out.append(Record({'id': id, 'name': name(id), 'held': held.count, 'keep': held.count - take, 'freed': take}))
        freed += take
        spare -= take
    return out


def withdraw_slots(items, pack, stackable=None):
    """The pack slots a withdrawal takes on top of the pack: a stackable line one slot, none when the stack is already held."""
    if stackable is None:
        stackable = lambda *_args: False
    slots = 0
    for line in items:
        item = Record(line) if isinstance(line, dict) else line
        if item.qty <= 0:
            continue
        id = item.id
        if id is not None and (item.stackable or id == COINS_ID or stackable(id)):
            _v12 = pack.get(id)
            if ((_v12 if _v12 is not None else 0)) == 0:
                slots += 1
            continue
        slots += item.qty
    return slots


def room_deposit_frees(snap, keep_ids, keep=None, stackable=None):
    """The least number of slots a deposit keeping `keepIds`, with `caps` (a cap of 0 beats the keep) and a food floor, frees from this pack. Why: a plan asks for its deposit for room only while this is above 0, as a deposit over a pack of needed items changes nothing."""
    if keep is None:
        keep = Record({})
    if stackable is None:
        stackable = lambda id: id == COINS_ID
    kept = set(keep_ids)
    caps = cap_map(keep)
    is_food = set((keep.foods if keep.foods is not None else []))
    floor = (keep.food_floor if keep.food_floor and keep.food_floor > 0 else ROOM_FOOD_FLOOR)
    freed = 0
    food = 0
    read = 0
    for id, count in (snap.inv_ids or {}).items():
        if count <= 0:
            continue
        stack = stackable(id)
        read += (1 if stack else count)
        if (id in UNBANKABLE_IDS):
            continue
        cap = caps.get(id)
        if not (id in kept) or (cap is not None and cap <= 0):
            freed += (1 if stack else count)
        elif cap is not None and count > cap and not stack:
            freed += count - cap
        else:
            if (id in is_food) and not stack:
                food += count
    if food > floor:
        freed += food - floor
    # Why: slots the pack read does not account for hold something unknown, so the deposit is worth its visit.
    unread = PACK_SLOTS - ((snap.free_slots if snap.free_slots is not None else PACK_SLOTS)) - read
    return (freed + unread if unread > 0 else freed)


def shed_all_but(snap, ids, keep, caps=None):
    """Caps at 0 every id of a set of alternates the pack holds except the one the quest goes on with."""
    if caps is None:
        caps = []
    for id in ids:
        if id != keep and held_id(snap, id) > 0 and not any([cap.id == id for cap in caps]):
            caps.append(Record({'id': id, 'qty': 0}))
    return caps


def pack_holders(pack):
    """What fills the pack, the most copies first, for a park reason that names it."""
    rows = sorted([(name, count) for name, count in pack.items() if count > 0], key=lambda pair: (-pair[1], pair[0]))
    return ('nothing read' if len(rows) == 0 else ', '.join([f'{count} {name}' for name, count in rows]))


def pack_signature(pack):
    """A pack by id in a fixed order, to tell one pack from another."""
    return ','.join([f'{id}:{count}' for id, count in sorted([(_1, count) for _1, count in list(pack.items()) if count > 0])])


def room_key(step):
    return f"{(step.reason if step.reason is not None else '')}|{(step.room if step.room is not None else 0)}"


class RoomNotes:
    """Remembers a deposit for room that left the pack short, so the same deposit is never asked again of the same pack."""
    _short = None

    def note(self, step, free, pack, names):
        """Records how a deposit for room ended; returns the shortfall's reason, or null once the room is made."""
        room = (step.room if step.room is not None else 0)
        if free >= room:
            self._short = None
            return None
        why = f'the deposit for room left {free} free slots of the {room} it is for, the pack held by {pack_holders(names)}'
        self._short = Record({'key': f'{room_key(step)}|{pack_signature(pack)}', 'why': why})
        return why

    def repeat(self, step, pack):
        """The park reason when this deposit is asked again over the same pack it last left short, else null."""
        if step.room is None or (self._short.key if self._short is not None else None) != f'{room_key(step)}|{pack_signature(pack)}':
            return None
        return f"\"{(step.reason if step.reason is not None else 'deposit for room')}\" asked again over the same pack: {self._short.why}, and nothing it keeps may be banked"

    def clear(self):
        self._short = None

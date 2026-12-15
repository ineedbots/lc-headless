"""Ported from rs2b0t's src/bot/api/ai/quests/engine/bankedDraw.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record
from rs2004.game import reader

__all__ = ['BANKED_DRAW_CAP', 'BANKED_DRAW_KIT', 'decision_key', 'with_one_drawn', 'draw_banked_quest_items']

BANKED_DRAW_CAP = 2
BANKED_DRAW_KIT = 'banked quest items'
COINS_ID = 995
RUNE_IDS = Record({'first': 554, 'last': 566})


def name_of(id):
    item = reader.item_type(id)
    if isinstance(item, dict):
        return item.get('name') or ''
    return item.name if item and item.name else ''


def same(a, b):
    return a is not None and b != '' and a.lower() == b.lower()


def step_needs(step, tool_ids, names):
    """What a step names as needed in the pack: the item it uses or equips, and a custom step's `needIds`."""
    if step.kind == 'custom':
        return list((step.need_ids if step.need_ids is not None else []))
    if step.kind == 'use_on' or step.kind == 'equip':
        return [id for id in tool_ids if same(step.item, names(id))]
    return []


def banks_it(step, id, name):
    """Why: a decision that changes only to bank or drop the item again gains nothing from drawing it."""
    if step.kind != 'deposit':
        return False
    return not (id in ((step.keep_ids if step.keep_ids is not None else []))) and not any([name != '' and ((same(keep, name) if step.exact_keep else (keep.lower() in name.lower()))) for keep in step.keep])


def tile_key(tile):
    return (f'{tile.x},{tile.z},{tile.level}' if tile else '')


def decision_key(step):
    """What tells two decisions apart: the kind and what the step acts on. Why: a custom step's name may print the pack, so only a wait's reason counts, as it is all there is to the decision."""
    if step.kind == 'talk':
        return f'talk|{step.stop.npc}|{tile_key(step.stop.anchor)}'
    elif step.kind == 'grab_ground':
        return f'grab|{step.item}|{tile_key(step.anchor)}'
    elif step.kind == 'pick_loc':
        return f'pick|{step.loc}|{step.op}|{step.item}|{tile_key(step.anchor)}'
    elif step.kind == 'interact_loc':
        return f'loc|{step.loc}|{step.op}|{tile_key(step.anchor)}'
    elif step.kind == 'use_on':
        return f'use|{step.item}|{step.target_kind}|{step.target}|{tile_key(step.anchor)}'
    elif step.kind == 'fight':
        return f'fight|{(step.npc_id if step.npc_id is not None else step.npc)}|{tile_key(step.anchor)}'
    elif step.kind == 'equip':
        return f'equip|{step.item}'
    elif step.kind == 'scan_bank':
        return 'scan_bank'
    elif step.kind == 'withdraw':
        return f"withdraw|{','.join([f'{(item.id if item.id is not None else item.name)}x{item.qty}' for item in step.items])}"
    elif step.kind == 'deposit':
        return f"deposit|{','.join(step.keep)}|{','.join(((step.keep_ids if step.keep_ids is not None else [])))}"
    elif step.kind == 'mine_rock':
        return f'mine|{step.rock}|{step.item}|{step.qty}'
    elif step.kind == 'buy':
        return f'buy|{step.item}|{step.qty}|{step.shop.npc}'
    elif step.kind == 'custom':
        return f'custom|{step.name}'
    elif step.kind == 'wait':
        return f'wait|{step.reason}'
    elif step.kind == 'done':
        return 'done'


def with_one_drawn(snap, id, name):
    """The snapshot with one copy of `id` moved from the bank to the pack, by id and by name; free slots are left as they were."""
    inv_ids = {_k: _v for _k, _v in (snap.inv_ids or {}).items()}
    _v2 = inv_ids.get(id)
    inv_ids[id] = ((_v2 if _v2 is not None else 0)) + 1
    bank_ids = {_k: _v for _k, _v in (snap.bank_ids or {}).items()}
    _v3 = bank_ids.get(id)
    left = ((_v3 if _v3 is not None else 0)) - 1
    if left > 0:
        bank_ids[id] = left
    else:
        bank_ids.pop(id, None)
    inv = {_k: _v for _k, _v in snap.inv.items()}
    bank = {_k: _v for _k, _v in (snap.bank or {}).items()}
    key = name.lower()
    if key != '':
        _v4 = inv.get(key)
        inv[key] = ((_v4 if _v4 is not None else 0)) + 1
        _v5 = bank.get(key)
        banked = ((_v5 if _v5 is not None else 0)) - 1
        if banked > 0:
            bank[key] = banked
        else:
            bank.pop(key, None)
    return snap.with_fields({'inv': inv, 'inv_ids': inv_ids, 'bank': bank, 'bank_ids': bank_ids})


def draw_banked_quest_items(module, snap, decided, skip=None, foods=None, names=None):
    """Draws one copy of each of the quest's own banked items the decided step needs, or that changes the decision when held. Why: a new quest banks the pack to nothing, so the next quest underway finds its key or seal in the bank and fetches it again or parks."""
    tool_ids = (getattr(module, 'tool_ids', None) or [])
    if len(tool_ids) == 0 or not snap.bank_known:
        return None
    if decided.kind == 'done' or decided.kind == 'deposit' or decided.kind == 'withdraw' or decided.kind == 'scan_bank':
        return None
    names = (names if names is not None else name_of)
    _v7 = (module.sustain.foods if getattr(module, 'sustain', None) else None)
    foods = set([food.lower() for food in list((_v7 if _v7 is not None else [])) + list((foods if foods is not None else []))])
    _fn8 = getattr(module, 'spent', None)
    _v9 = (_fn8(snap) if _fn8 is not None else None)
    spent = set((_v9 if _v9 is not None else []))

    # Why: coins, runes and food are stock a kit counts out, not quest state.
    def stock(id):
        return id == COINS_ID or (id >= RUNE_IDS.first and id <= RUNE_IDS.last) or (names(id).lower() in foods)

    def banked(id):
        return id > 0 and not stock(id) and not (id in spent) and (((snap.inv_ids.get(id) if snap.inv_ids is not None else None) if (snap.inv_ids.get(id) if snap.inv_ids is not None else None) is not None else 0)) == 0 and not ((id in snap.worn_ids) if snap.worn_ids is not None else None) and (((snap.bank_ids.get(id) if snap.bank_ids is not None else None) if (snap.bank_ids.get(id) if snap.bank_ids is not None else None) is not None else 0)) > 0 and not (skip(id) if skip is not None else None)

    want = set([_x for _x in step_needs(decided, tool_ids, names) if banked(_x)])
    # Why: each candidate is tried with the ones already wanted drawn, so of two banked alternate pickaxes only the first is taken.
    current = snap
    base = decision_key(decided)
    for id in tool_ids:
        if (id in want) or not banked(id):
            continue
        trial = with_one_drawn(current, id, names(id))
        alt = module.decide(trial)
        if decision_key(alt) == base or banks_it(alt, id, names(id)):
            continue
        want.add(id)
        current = trial
        base = decision_key(alt)
    if len(want) == 0:
        return None
    items = [(Record({'name': names(id) or f'obj {id}', 'id': id, 'qty': 1})) for id in sorted(list(want), key=lambda a: a)]
    return Record({'kind': 'withdraw', 'kit': BANKED_DRAW_KIT, 'items': items})

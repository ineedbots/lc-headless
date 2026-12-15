"""Bank and pack planning from rs2b0t's quests/engine/kit.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record
from rs2004.quests.engine.types import quest_step


def kit_line_held(line, snap):
    worn = 1 if line.worn and snap.worn_ids and line.id in snap.worn_ids else 0
    return (snap.inv_ids or {}).get(line.id, 0) + worn


def resolve_kit_alts(lines, snap):
    resolved = []
    for line in lines:
        if not line.alts:
            resolved.append(line)
            continue
        options = [line] + line.alts
        choice = None
        for option in options:
            if (snap.inv_ids or {}).get(option.id, 0) or (line.worn and option.id in (snap.worn_ids or [])):
                choice = option
                break
        if not choice and snap.bank_known:
            choice = ([opt for opt in options if (snap.bank_ids or {}).get(opt.id, 0)] or [None])[0]
        choice = choice or line
        fields = {key: value for key, value in line._fields.items()}
        fields['id'] = choice.id
        fields['name'] = choice.name
        fields['alts'] = None
        resolved.append(Record(fields))
    return resolved


def kit_satisfied(lines, snap):
    return all([line.optional or kit_line_held(line, snap) >= line.qty for line in resolve_kit_alts(lines, snap)])


def kit_slots(lines):
    return sum([1 if line.stackable else line.qty for line in lines if not line.worn and line.qty > 0])


def plan_kit(lines, snap):
    plan = Record({'withdraw': [], 'missing': [], 'satisfied': True})
    for line in resolve_kit_alts(lines, snap):
        short = line.qty - kit_line_held(line, snap)
        if short <= 0:
            continue
        if not line.optional:
            plan.satisfied = False
        banked = (snap.bank_ids or {}).get(line.id, 0) if snap.bank_known else 0
        take = min(short, banked)
        if take:
            item = {'name': line.name, 'id': line.id, 'qty': take}
            if line.stackable:
                item['stackable'] = True
            plan.withdraw.append(item)
        if take < short and not line.optional:
            plan.missing.append(f'{short - take} {line.name}')
    return plan


def kit_step(kit, lines, snap, bank=None, room=None):
    plan = plan_kit(lines, snap)
    if plan.satisfied and not plan.withdraw:
        return None
    if not snap.bank_known:
        return quest_step('scan_bank', bank=bank)
    if not plan.withdraw:
        return quest_step('wait', reason=kit + ': the bank holds no ' + ', '.join(plan.missing))
    return quest_step('withdraw', kit=kit, items=plan.withdraw, bank=bank, room=room or Record({}))

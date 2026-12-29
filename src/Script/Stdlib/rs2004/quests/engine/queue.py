"""Which quest runs next, and the queue's rows: rs2b0t's api/ai/quests/engine/queue.ts (MIT, see thirdparty/rs2b0t)."""

import math

__all__ = ['QueueRow', 'next_quest', 'next_to_prepare', 'training_short', 'queue_rows']


class QueueRow:
    """A quest in the queue: status is 'DONE', 'RUNNING', 'READY', 'PARKED', 'BLOCKED' or 'UNKNOWN', with why."""

    def __init__(self, id='', name='', status='UNKNOWN', reasons=None):
        self.id = id
        self.name = name
        self.status = status
        self.reasons = reasons if reasons is not None else []

    def __repr__(self):
        return f'QueueRow({repr(self.id)}, {repr(self.status)}, {repr(self.reasons)})'


def next_quest(order, picked, elig, parked):
    """The first picked quest that's READY and not parked; else the first READY one; else None."""
    ready = [id for id in order if id in picked and elig.get(id) is not None and elig[id].status == 'READY']
    for id in ready:
        if id not in parked:
            return id
    return ready[0] if len(ready) > 0 else None


def _xp_at_level(level):
    return math.floor(sum([math.floor(n + 300 * 2 ** (n / 7)) for n in range(1, level)]) / 4)


def training_short(record, player):
    return sum([max(0, _xp_at_level(req.level) - _xp_at_level(player.skill_levels.get(req.skill, 1)))
                for req in (record.requirements.skills or [])])


def next_to_prepare(order, record, player, can_prepare):
    best = None
    short = None
    for id in order:
        candidate = record(id)
        if candidate is None or not can_prepare(id):
            continue
        missing = training_short(candidate, player)
        if short is None or missing < short:
            best = id
            short = missing
    return best


def queue_rows(order, picked, elig, parked, running_id):
    rows = []
    for id in order:
        if id not in picked:
            continue
        el = elig.get(id)
        # Completion comes from the server; the engine can still be returning to a bank.
        if el is not None and el.status == 'DONE':
            rows.append(QueueRow(id, el.name, 'DONE', el.reasons))
        elif id == running_id:
            rows.append(QueueRow(id, el.name if el is not None else id, 'RUNNING', []))
        elif el is None:
            rows.append(QueueRow(id, id, 'UNKNOWN', ['eligibility not evaluated yet']))
        elif id in parked and el.status == 'READY':
            rows.append(QueueRow(id, el.name, 'PARKED', ['no progress — parked']))
        else:
            rows.append(QueueRow(id, el.name, el.status, el.reasons))
    return rows

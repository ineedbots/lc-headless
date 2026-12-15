"""Ported from rs2b0t's src/bot/api/ai/quests/engine/nearDeaths.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['NEAR_DEATHS_TO_HOLD', 'NEAR_DEATH_WINDOW_MS', 'NEAR_DEATH_HOLD_MS', 'near_death_hold_until', 'NearDeathLedger']

NEAR_DEATHS_TO_HOLD = 2
NEAR_DEATH_WINDOW_MS = 24 * 60 * 60000
NEAR_DEATH_HOLD_MS = 2 * 60 * 60000


def near_death_hold_until(marks, now, cap=None):
    """When a step with these near-deaths (epoch ms) may run again, or null below its cap; `cap` 0 or absent is the default."""
    limit = (cap if cap and cap > 0 else NEAR_DEATHS_TO_HOLD)
    recent = [at for at in marks if at > now - NEAR_DEATH_WINDOW_MS]
    if len(recent) < limit:
        return None
    hold = NEAR_DEATH_HOLD_MS
    for i in range(limit, len(recent)):
        if not (hold < NEAR_DEATH_WINDOW_MS):
            break
        hold *= 2
    return max(recent) + min(hold, NEAR_DEATH_WINDOW_MS)


class NearDeathLedger:
    """Lost fights, teleports out and deaths per quest step, and the holds they put on their quests."""

    def __init__(self):
        self._marks = {}
        self._holds = {}

    def note(self, quest, step, now, cap=None):
        key = f'{quest}|{step}'
        _v1 = self._marks.get(key)
        marks = list([at for at in ((_v1 if _v1 is not None else [])) if at > now - NEAR_DEATH_WINDOW_MS]) + [now]
        self._marks[key] = marks
        until = near_death_hold_until(marks, now, cap)
        if until is not None:
            _v2 = self._holds.get(quest)
            self._holds[quest] = max(until, (_v2 if _v2 is not None else 0))
        return Record({'count': len(marks), 'cap': (cap if cap and cap > 0 else NEAR_DEATHS_TO_HOLD), 'until': until})

    def held(self, quest, now):
        """Whether a quest is held out of the queue at `now`; an ended hold is forgotten."""
        until = self._holds.get(quest)
        if until is None:
            return False
        if until > now:
            return True
        self._holds.pop(quest, None)
        return False

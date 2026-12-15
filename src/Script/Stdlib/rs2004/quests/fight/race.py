"""Ported from rs2b0t's src/bot/api/ai/quests/fight/race.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['RACE_WARMUP_MS', 'RACE_NO_PROGRESS_MS', 'RACE_MARGIN', 'RACE_SETTLE_MS', 'RACE_SAMPLE_PERCENT', 'scripted_loss', 'FightRace', 'race_lost']

# docs/reference/quest-fight-model.md
RACE_WARMUP_MS = 20000
RACE_NO_PROGRESS_MS = 60000
RACE_MARGIN = 1.15
RACE_SETTLE_MS = 45000
RACE_SAMPLE_PERCENT = 15
SCRIPTED_LOSSES = set([1293])


def scripted_loss(npc_id):
    """Whether the content scripts the fight against this npc id to be lost."""
    return (npc_id in SCRIPTED_LOSSES)


class FightRace:
    """Why: a bite landing in the same tick as a hit hides the hit, so the sum is a floor on the damage taken."""
    _start_ms = -1
    _hp_prev = 0
    _lost = 0

    def observe(self, now_ms, hp):
        """Folds one poll in; HP 0 means not read yet."""
        if self._start_ms < 0:
            self._start_ms = now_ms
        if hp <= 0:
            return
        if self._hp_prev > 0 and hp < self._hp_prev:
            self._lost += self._hp_prev - hp
        self._hp_prev = hp

    def elapsed_ms(self, now_ms):
        return (0 if self._start_ms < 0 else now_ms - self._start_ms)

    def taken(self):
        return self._lost


def seconds(ms):
    return f'{round(ms / 1000)}s'


def race_lost(r):
    """Whether the fight so far says it is being lost, from its own pace and no model."""
    no = Record({'lost': False, 'why': ''})
    if r.elapsed_ms < RACE_WARMUP_MS:
        return no
    reserve = max(r.peak_hit, 3)
    if r.taken < reserve:
        return no
    pool = r.hp + r.food_heal
    usable = pool - reserve
    progress = (r.foe_total - r.foe_health if r.foe_total > 0 else 0)
    if progress <= 0:
        if r.elapsed_ms >= RACE_NO_PROGRESS_MS and r.taken * 3 >= pool:
            return Record({
                'lost': True,
                'why': f"{f'{r.taken:.0f}'} hitpoints lost in {seconds(r.elapsed_ms)} and the target's health bar has not moved (the account has {r.hp} hitpoints and food worth {r.food_heal} more)",
            })
        return no
    settled = r.elapsed_ms >= RACE_SETTLE_MS or progress * 100 >= RACE_SAMPLE_PERCENT * r.foe_total or r.taken * 2 >= usable
    if not settled:
        return no
    secs = r.elapsed_ms / 1000
    cost = r.taken / secs * (r.foe_health / (progress / secs))
    if cost * RACE_MARGIN <= usable:
        return no
    return Record({
        'lost': True,
        'why': f"at this pace ({f'{r.taken:.0f}'} hitpoints lost and {progress} of the target's {r.foe_total} taken off in {seconds(r.elapsed_ms)}) the other {r.foe_health} cost about {f'{cost:.0f}'} more, and the account has {r.hp} hitpoints and food worth {r.food_heal}",
    })

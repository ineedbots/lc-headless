"""Ported from rs2b0t's src/bot/api/ai/quests/fight/decide.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.combat import MIN_EAT_HP
from rs2004.catalogs.record import Record

__all__ = ['FIGHT_STALL_EATS', 'FIGHT_CLICK_MIN_MS', 'FIGHT_CLICK_IDLE_MS', 'FIGHT_CLICK_ANY_MS', 'FIGHT_UNHIT_MS', 'FIGHT_STUCK_MS', 'FIGHT_RETARGET_UNHIT_MS', 'FIGHT_RETARGET_STUCK_MS', 'FIGHT_RETARGET_MAX', 'FIGHT_UNREACHABLE_MS', 'fight_eat_line', 'start_gate', 'FightWatch', 'decide_fight']

from rs2004.quests.fight.leave import leave_on_rate, threatened
from rs2004.quests.fight.model import fight_start_hp, foe_eat_line
from rs2004.quests.fight.race import FightRace, RACE_WARMUP_MS, race_lost, scripted_loss
FIGHT_STALL_EATS = 6
FIGHT_CLICK_MIN_MS = 1500
FIGHT_CLICK_IDLE_MS = 3000
FIGHT_CLICK_ANY_MS = 8000
FIGHT_UNHIT_MS = 90000
FIGHT_STUCK_MS = 120000
FIGHT_RETARGET_UNHIT_MS = 6000
FIGHT_RETARGET_STUCK_MS = 15000
FIGHT_RETARGET_MAX = 3
FIGHT_UNREACHABLE_MS = 6000
MINUTE_MS = 60000


def fight_eat_line(max_hp, peak_hit):
    """The hitpoints the account must not fight under with its last bite: twice the foe's peak hit, never under a quarter of max HP."""
    return foe_eat_line(max(MIN_EAT_HP, (max_hp // 4)), peak_hit, max_hp)


def start_gate(hp, max_hp, food, peak_hit):
    """Before the first blow: go, eat up to the start line, or refuse a fight the leave rule would end at once."""
    if max_hp <= 0 or hp >= fight_start_hp(max_hp, peak_hit):
        return 'go'
    if food > 0:
        return 'eat'
    return ('refuse' if hp <= fight_eat_line(max_hp, peak_hit) else 'go')


def health_fell(prev, cur):
    """Whether the bar went down between two looks; a bar read for the first time counts, a bar that went up does not."""
    if cur.total <= 0:
        return False
    if prev.total <= 0:
        return cur.health < cur.total
    return cur.health < prev.health


def secs(ms):
    return f'{round(ms / 1000)}s'


class FightWatch:
    """Folds the looks at one target into readings; a new target starts a new watch."""
    _started = False
    _start = 0
    _food_seen = 0
    _eats = 0
    _ate_since_click = False
    _hit_at = -1
    _fell_at = -1
    _swung = False
    _unreach_at = -1

    def __init__(self, peak_hit, priced):
        self._peak_hit = peak_hit
        self._priced = priced
        self._race = FightRace()
        self._bar = Record({'health': 0, 'total': 0})
        self._last_click = -float('inf')

    def observe(self, now, v):
        if not self._started:
            self._started = True
            self._start = now
            self._food_seen = v.food
        if v.swung:
            self._swung = True
        if v.food < self._food_seen:
            self._eats += self._food_seen - v.food
            self._ate_since_click = True
        self._food_seen = v.food
        if self._hit_at < 0 and (v.total > 0 or v.in_combat):
            self._hit_at = now
        cur = Record({'health': v.health, 'total': v.total})
        if health_fell(self._bar, cur):
            self._eats = 0
            self._fell_at = now
        if cur.total > 0:
            self._bar = cur
        if not v.unreachable:
            self._unreach_at = -1
        elif self._unreach_at < 0:
            self._unreach_at = now
        self._race.observe(now, v.hp)
        elapsed = self._race.elapsed_ms(now)
        unhit_ms = (now - self._start if self._hit_at < 0 else 0)
        stuck_ms = (0 if self._hit_at < 0 else now - ((self._hit_at if self._fell_at < 0 else self._fell_at)))
        return Record({
            'hp': v.hp,
            'max_hp': v.max_hp,
            'food': v.food,
            'eat_line': fight_eat_line(v.max_hp, self._peak_hit),
            'eats_since_progress': self._eats,
            'since_click_ms': now - self._last_click,
            'ate_since_click': self._ate_since_click,
            'target_in_combat': v.in_combat,
            'unhit_ms': unhit_ms,
            'stuck_ms': stuck_ms,
            'swung': self._swung,
            'hit_by_other': v.other_attacker and self._race.taken() > 0,
            'can_retarget': v.other_attacker,
            'unreachable_ms': (0 if self._unreach_at < 0 else now - self._unreach_at),
            'scripted': scripted_loss(v.npc_id),
            'rate': (self._race.taken() / (elapsed / MINUTE_MS) if elapsed >= RACE_WARMUP_MS else 0),
            'priced': self._priced,
            'race': Record({
            'elapsed_ms': elapsed,
            'taken': self._race.taken(),
            'foe_health': self._bar.health,
            'foe_total': self._bar.total,
            'hp': v.hp,
            'food_heal': v.food_heal,
            'peak_hit': self._peak_hit,
        }),
        })

    def clicked(self, now):
        self._last_click = now
        self._ate_since_click = False


on = Record({'action': 'on', 'why': ''})


def decide_fight(r, own=None):
    """Why: retreat is judged before the attack, as a fight being lost is not made better by clicking again."""
    if not r.scripted:
        off = give_up(r, own)
        if off:
            return off
    if r.since_click_ms < FIGHT_CLICK_MIN_MS:
        return on
    if r.ate_since_click:
        return Record({'action': 'attack', 'why': 'eating cleared the attack'})
    if not r.target_in_combat and r.since_click_ms >= FIGHT_CLICK_IDLE_MS:
        return Record({'action': 'attack', 'why': 'no hit on the target'})
    if r.since_click_ms >= FIGHT_CLICK_ANY_MS:
        return Record({'action': 'attack', 'why': 'the attack is due again'})
    return on


def give_up(r, own=None):
    if r.eat_line > 0 and r.max_hp > 0 and r.hp <= r.eat_line and r.food <= 1:
        return Record({
            'action': 'leave',
            'why': f'hitpoints {r.hp}/{r.max_hp} are at the eat line ({r.eat_line}) with {r.food} food left',
        })
    mine = (own(r) if own is not None else None)
    if mine:
        return Record({'action': 'leave', 'why': mine})
    if r.eats_since_progress >= FIGHT_STALL_EATS:
        return Record({
            'action': 'leave',
            'why': f'ate {r.eats_since_progress} times and the target\'s health has not gone down',
        })
    race = race_lost(r.race)
    if r.hit_by_other and r.unhit_ms > 0:
        if r.can_retarget and r.unhit_ms >= FIGHT_RETARGET_UNHIT_MS:
            return Record({
                'action': 'retarget',
                'why': f'no hit on it in {secs(r.unhit_ms)} and another npc is on the account',
            })
        if r.unhit_ms >= FIGHT_UNHIT_MS:
            return Record({
                'action': 'drop',
                'why': f'no hit on it in {secs(r.unhit_ms)} while another npc fought the account',
            })
        if race.lost:
            return Record({
                'action': 'drop',
                'why': f'another npc is on the account and no hit has landed on this one ({race.why})',
            })
    unhurt = r.race.foe_total <= 0 or r.race.foe_health >= r.race.foe_total
    if r.hit_by_other and r.unhit_ms == 0 and r.stuck_ms > 0 and unhurt:
        if r.can_retarget and r.stuck_ms >= FIGHT_RETARGET_STUCK_MS:
            return Record({
                'action': 'retarget',
                'why': f'its bar has not moved in {secs(r.stuck_ms)} and another npc is on the account',
            })
        if race.lost:
            return Record({
                'action': 'drop',
                'why': f'another npc is on the account and this one\'s bar has not moved ({race.why})',
            })
    if r.unhit_ms > 0 and r.unreachable_ms >= FIGHT_UNREACHABLE_MS:
        return Record({'action': 'drop', 'why': 'no route reaches it and no hit has landed on it'})
    if r.unhit_ms >= FIGHT_UNHIT_MS:
        return (Record({
            'action': 'drop',
            'why': f'attacked it for {secs(r.unhit_ms)} and not one hit landed: the attack is refused',
        }) if r.swung else Record({
            'action': 'drop',
            'why': f'clicked Attack for {secs(r.unhit_ms)} and the account never swung: its weapon or ammunition cannot attack',
        }))
    if r.stuck_ms >= FIGHT_STUCK_MS:
        return Record({'action': 'drop', 'why': f'hits landed for {secs(r.stuck_ms)} and its health has not gone down'})
    if leave_on_rate(r.rate, r.priced, r.hp, r.max_hp, r.food):
        price = (f"a price of {f'{r.priced:.0f}'}" if r.priced > 0 else 'no price')
        return Record({
            'action': 'leave',
            'why': f"losing {f'{r.rate:.0f}'} hitpoints a minute against {price}, at {r.hp}/{r.max_hp} with {r.food} food",
        })
    return (Record({'action': 'leave', 'why': race.why}) if race.lost and threatened(r.rate, r.hp, r.max_hp, r.food) else None)

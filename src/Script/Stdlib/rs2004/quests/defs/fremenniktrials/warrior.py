"""Ported from rs2b0t's src/bot/api/ai/quests/defs/fremenniktrials/warrior.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.game import PLAYER_FACE_BASE
from rs2004.messages import game_messages
import _core
from rs2004.items import inventory
from rs2004.quests.engine.types import quest_step
from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.entities import npcs
from rs2004.catalogs.tasks import sustain
from rs2004.execution import event_signal
from rs2004.game import game, skills
from rs2004.quests.defs.fremenniktrials.areas import FT_LOC, FT_TILE, THORVALD, in_battleground
from rs2004.quests.defs.fremenniktrials.seer import peer_bank_step
from rs2004.quests.defs.fremenniktrials.supplies import banked, food_names, scan_bank, walk_to
from rs2004.quests.defs.trollstronghold.combat import attackable
from rs2004.quests.engine.types import has_flag
from rs2004.quests.exec.prompts import settle_scene
from rs2004.reach import reach
from rs2004.tabs import prayer

__all__ = ['warrior_step', 'leave_loft_step', 'on_loft', 'koschei_food_allowed', 'PROTECT_MELEE_LEVEL', 'PROVEN_PRAYER']

KOSCHEI = 'Koschei the deathless'
# The forms change type while retaining the same NPC index.
FORM_IDS = [1290, 1291, 1292, 1293]


def koschei_food_allowed():
    """Food is useful only while a known first, second or third form is present."""
    target = attackable(KOSCHEI, 14)
    return target is not None and target.id in FORM_IDS[:3]


# Why: `viking_honour_death` passes the trial on the blow that would have killed you.
# Why: Koschei's 4th form has 255 hitpoints and 255 defence against a strength of 5, so the fight ends in your death.
def warrior_step(snap):
    """Thorvald's trial: fight Koschei bare-handed until he wins."""
    if has_flag(snap.progress, 'warrior-done'):
        return None
    if not has_flag(snap.progress, 'warrior-started'):
        return Record({'kind': 'talk', 'stop': THORVALD(['Yes'])})
    if in_battleground(snap.tile):
        return Record({'kind': 'custom', 'name': 'fight Koschei to the death', 'run': fight_koschei})
    # Peer banks the entire pack, so clear equipment before withdrawing the food the ladder permits.
    foods = set([name.lower() for name in thorvald_food_names()])
    if any([name not in foods for name in snap.inv]) or len(snap.worn) > 0:
        return peer_bank_step(snap)
    if not snap.bank_known:
        return scan_bank()
    held = sum([snap.inv.get(name, 0) for name in foods])
    stock = [Record({'name': name, 'count': banked(snap, name)}) for name in thorvald_food_names()]
    draw = thorvald_food_draw(held, snap.free_slots if snap.free_slots is not None else 28 - held, stock)
    if draw:
        return Record({'kind': 'withdraw', 'items': draw, 'bank': FT_TILE.SEERS_BANK})
    return Record({'kind': 'custom', 'name': "climb down to Thorvald's battleground", 'run': enter_battleground})


def battleground_step(snap):
    """The fight, whatever the journal says, once the account is down in the battleground."""
    return (quest_step('custom', name='fight Koschei to the death', run=fight_koschei) if in_battleground(snap.tile) else None)


def thorvald_food_names():
    """Best first; the configured quest food leads."""
    return food_names()


THORVALD_FOOD_FLOOR = 10


# Why: Protect from Melee alone carries the first 3 forms only while prayer lasts, and the content drains it all at the 4th form's change.
def thorvald_food_draw(held, free_slots, bank):
    """What to withdraw for Thorvald's battleground: under the floor, fill every free slot with the best food the bank holds. Empty when the pack is fed or the bank has nothing to add, so a thin bank never loops the trial through the bank."""
    if held >= THORVALD_FOOD_FLOOR:
        return []
    draw = []
    room = free_slots
    for food in bank:
        if room <= 0:
            break
        qty = min(room, food.count)
        if qty > 0:
            draw.append(Record({'name': food.name, 'qty': qty}))
            room -= qty
    return draw


# Why: the honourable death drops you on Thorvald's loft, which the walker has no baked edge off, so every route out reads unreachable until this ladder is climbed.
def on_loft(here):
    """Where `viking_honour_death` teleports the character, and the only exit that means the trial passed."""
    return not not here and here.level == 1 and FT_TILE.WARRIOR_LOFT.distance_to(here) <= 6


def leave_loft_step(snap):
    """The climb down from the loft, whatever the quest is doing next."""
    if not on_loft(snap.tile):
        return None
    return Record({'kind': 'custom', 'name': 'climb down from the loft', 'run': leave_loft})


def enter_battleground(log):
    status = yield from reach.loc_op('Ladder', 'Climb-down', FT_TILE.WARRIOR_LADDER, lambda: in_battleground(game.tile()), id=FT_LOC.WARRIOR_LADDER, expect_ms=15000, log=log)
    return status == 'done'


KOSCHEI_FORMS = {_k: _v for _k, _v in [
    [1290, Record({'form': 1, 'hitpoints': 30, 'max_hit': 3})],
    [1291, Record({'form': 2, 'hitpoints': 50, 'max_hit': 5})],
    [1292, Record({'form': 3, 'hitpoints': 70, 'max_hit': 7})],
    [1293, Record({'form': 4, 'hitpoints': 255, 'max_hit': 1})],
]}


# Why: each Koschei is spawned for one player (`%npc_aggressive_player`) and `[opnpc2,viking_enemy1..4]` refuses anyone else with "That is not your opponent!".
# Why: with 2 accounts in the arena the nearest Koschei was often the other's, and the swings went nowhere for minutes while the account's own beat on it.
def pick_own_koschei(seen, self_slot, self_face, own, refused):
    """The account's own Koschei among those in view: the one already known as its own, else the one facing the account or that it faces, else the only one facing no other player. Never one an attack was refused on. Null to wait: 2 that face nobody could be either."""
    if own >= 0 and any([k.index == own for k in seen]):
        return own
    open = [k for k in seen if not (k.index in refused)]
    facing = ([k for k in open if (self_slot >= 0 and k.face_entity == PLAYER_FACE_BASE + self_slot) or (self_face >= 0 and self_face < PLAYER_FACE_BASE and k.index == self_face)] or [None])[0]
    if facing:
        return facing.index
    free = [k for k in open if k.face_entity < PLAYER_FACE_BASE]
    return (free[0].index if len(free) == 1 else None)


# Why: `npc_changetype` keeps the npc index through the forms, and the client keeps the bar the old form's killing hit drew (0 of 30) until a hit lands on the new one, which `npc_statheal` has healed to full.
def koschei_hp_left(npc_id, health, total):
    """Koschei's hitpoints left from his health bar; a bar whose total is not this form's own hitpoints is an older form's, so he is read at full."""
    form = KOSCHEI_FORMS.get(npc_id)
    if not form:
        return None
    if total != form.hitpoints:
        return form.hitpoints
    return max(health, 0)


# Why: the 4th form hits at most 1, and its hit landing on exactly 0 is the honour death that passes the trial, so a bite or a retreat there only delays the pass.
# Why: the first 3 forms kill outright (an ordinary death in Lumbridge), so with no food and no prayer the ladder up is the way out of a lost fight.
def koschei_turn(form, max_hit, hp, max_hp, food, protected_now):
    """Fight on, eat, or leave by the ladder up, given the form and the account's state."""
    if form >= 4:
        return 'fight'
    danger = hp <= 2 * max_hit
    if food > 0 and hp < max_hp and (danger or hp * 2 <= max_hp):
        return 'eat'
    if danger and food == 0 and not protected_now:
        return 'leave'
    return 'fight'


FIGHT_GUARD = 3000
PROTECT_MELEE = 'protect from melee'
PROTECT_MELEE_LEVEL = 43
NOT_YOURS = 'that is not your opponent'
UNDER_ATTACK = 'already under attack'
# Why: `player_in_combat_check` refuses "I'm already under attack!" while the old form's uid is the player's `%aggressive_npc`, for up to 8 ticks after its last hit.
REFUSED_RETRY_TICKS = 8
# Prayer 70 provides a larger buffer while punching through the first three forms.
PROVEN_PRAYER = 70


# Why: only the 4th form is wired to `viking_honour_death`; the first 3 kill an unarmed character outright, even at 70 stats.
# Protect from Melee blocks damage while it lasts; food covers the remainder, then protection drops for form 4.
def fight_koschei(log):
    """Beat the first 3 forms with food and prayer, then let the 4th win."""
    log('unarmed against Koschei — three forms to beat, then the fourth passes the trial by killing you')
    can_pray = skills.level('prayer') >= PROTECT_MELEE_LEVEL
    if not can_pray:
        log(f'prayer below {PROTECT_MELEE_LEVEL} — the first three forms will land every hit')
    game.set_auto_retaliate(True)
    foods = set([name.lower() for name in thorvald_food_names()])
    refused = set()
    own = -1
    attacking = None
    attack_mark = game_messages.mark()
    retry_at = 0
    reported = -1
    reported_form = None
    for i in range(FIGHT_GUARD):
        if not in_battleground(game.tile()):
            if on_loft(game.tile()):
                log('Koschei landed the last blow — the trial is passed')
                return True
            log('left Koschei\'s battleground without the safe loft landing — trial not passed')
            return False
        if event_signal.pending():
            log('yielding to a random event')
            return False
        if attacking and game_messages.saw_since(attack_mark, NOT_YOURS):
            log(f'Koschei npc {attacking.index} is another player\'s ("That is not your opponent!")')
            refused.add(attacking.index)
            own = -1
            attacking = None
        elif attacking and game_messages.saw_since(attack_mark, UNDER_ATTACK):
            log(f'the attack was refused ("I\'m already under attack!") — trying again in {REFUSED_RETRY_TICKS} ticks')
            retry_at = game.tick() + REFUSED_RETRY_TICKS
            attacking = None
        attack_mark = game_messages.mark()
        near = npcs.query().name(KOSCHEI).within(20).results()
        face = game.facing()
        facing = face[1] if face and face[0] == 'npc' else -1
        seen = []
        for npc in near:
            target = getattr(npc, 'target', None)
            slot = PLAYER_FACE_BASE + target[1] if target and target[0] == 'player' else -1
            seen.append(Record({'index': npc.index, 'face_entity': slot}))
        pick = pick_own_koschei(seen, _core.get_pid(), facing, own, refused)
        target = ([n for n in near if n.index == pick] or [None])[0]
        if not target:
            yield from execution.delay_ticks(2)
            continue
        if target.id != reported_form:
            reported_form = target.id
            if reported_form in FORM_IDS:
                log(f'Koschei form {FORM_IDS.index(reported_form) + 1}/4')
        if reported_form in FORM_IDS[:3]:
            # Outside combat, shared upkeep drops protection; raising it again here would prevent reengaging.
            if game.in_combat():
                before = game.tick()
                yield from sustain.run()
                if game.tick() != before:
                    continue
            if can_pray and prayer.points() > 0 and not prayer.active(PROTECT_MELEE):
                yield from prayer.set(PROTECT_MELEE, True)
                continue
        elif reported_form == FORM_IDS[3] and prayer.active(PROTECT_MELEE):
            yield from prayer.set(PROTECT_MELEE, False)
            continue
        if own != target.index:
            own = target.index
            log(f'Koschei npc {own} is this account\'s own ({len(near)} in view)')
        _v1 = KOSCHEI_FORMS.get(target.id)
        form = (_v1 if _v1 is not None else Record({'form': 1, 'hitpoints': 70, 'max_hit': 7}))
        now = game.tick()
        if now - reported >= 40:
            reported = now
            _v2 = koschei_hp_left(target.id, target.health, target.max_health)
            left = (_v2 if _v2 is not None else '?')
            log(f"{KOSCHEI} form {form.form}: {left}/{form.hitpoints} left; hp={skills.effective('hitpoints')}/{skills.level('hitpoints')} prayer={prayer.points()}")
        food = [item for item in inventory.items() if (((item.name if item.name is not None else '')).lower() in foods)]
        turn = koschei_turn(form.form, form.max_hit, skills.effective('hitpoints'), skills.level('hitpoints'), len(food), prayer.active(PROTECT_MELEE))
        if turn == 'eat':
            before = skills.effective('hitpoints')
            if food[0].interact('Eat'):
                yield from execution.delay_until(lambda: skills.effective('hitpoints') > before, 3000)
            attacking = None
            continue
        if turn == 'leave':
            log(f"Koschei form {form.form} is winning (hp {skills.effective('hitpoints')}, no food, no prayer) — leaving by the ladder up")
            yield from climb_out(log)
            return False
        changed = not attacking or attacking.index != target.index or attacking.id != target.id
        if (changed or not game.in_combat()) and now >= retry_at:
            if attacking and attacking.index == target.index and attacking.id != target.id:
                log(f'Koschei changed to form {form.form} — attacking again')
            if target.interact('Attack'):
                attacking = Record({'index': target.index, 'id': target.id})
        yield from execution.delay_ticks(1)
    log(f'gave up on Koschei after {FIGHT_GUARD} ticks')
    return False


# Why: no walker edge leaves the battleground, so a lost fight goes up its own ladder, which also deletes the account's Koschei.
def climb_out(log):
    """Leave the battleground by its ladder up, auto-retaliate off so a hit cannot turn the account back to him."""
    game.set_auto_retaliate(False)
    status = yield from reach.loc_op('Ladder', 'Climb-up', FT_TILE.WARRIOR_LADDER_UP, lambda: not in_battleground(game.tile()), id=FT_LOC.WARRIOR_LADDER_UP, expect_ms=15000, log=log)
    if status != 'done':
        log("the battleground's ladder up did not take the account out")
    return status == 'done'


def leave_loft(log):
    _w1 = yield from walk_to(FT_TILE.WARRIOR_LOFT_LADDER, 1, log)
    if not (_w1):
        return False
    yield from settle_scene()
    status = yield from reach.loc_op('Ladder', 'Climb-down', FT_TILE.WARRIOR_LOFT_LADDER, lambda: (game.tile().level if game.tile() is not None else None) == 0, id=FT_LOC.WARRIOR_LADDER_DOWN, expect_ms=15000, log=log)
    return status == 'done'

"""Ported from rs2b0t's src/bot/api/ai/quests/defs/horror/fight.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.catalogs.tasks import sustain
from rs2004.dialogue import chat_dialog
from rs2004.entities import npcs
from rs2004.game import game, skills
from rs2004.items import equipment, inventory
from rs2004.quests.defs.horror.areas import HD_ID, HD_TILE
from rs2004.quests.defs.horror.prayer import MISSILES_PRAYER_LEVEL, PRAYER_DOSES, should_drink, should_top_up_eat
from rs2004.quests.defs.horror.supplies import melee_ready, melee_weapon_name
from rs2004.quests.exec.primitives import drive_dialog
from rs2004.quests.exec.prompts import settle_scene
from rs2004.quests.prayer import quest_prayer_state, hold_protection
from rs2004.quests.fight.itembonusdb import ITEM_BONUS_DB
from rs2004.quests.defs.horror.food import BOSS_FOOD
from rs2004.quests.defs.horror.dungeon import leave_for_supplies
from rs2004.quests.prayer import PRAYER_FLOOR, PRAYER_POTION_IDS
from rs2004.reach import reach
from rs2004.tabs import prayer
from rs2004.traversal import traversal

__all__ = ['FORM_ELEMENT', 'RANGED_FORM', 'MELEE_FORM', 'IMMUNE_FORMS', 'MOTHER_IDS', 'spell_tier', 'point_upkeep_at', 'fight_junior', 'fight_mother']

MAGIC_TAB = 6
DAGANNOTH_JR = 1347
# Why: `npc_max_dealt` zeroes every hit the current form isn't weak to, so the form's npc id from `npc_changetype` picks the spell.
# The mother's 6 forms.
FORM_ELEMENT = {
    1348: 'Wind',
    1349: 'Wind',
    1350: 'Wind',
    1351: 'Wind',
    1352: 'Water',
    1353: 'Fire',
    1354: 'Earth',
}
# Why: no spell touches `horror_dagganoth_ranged` (1355) or `horror_dagganoth_melee` (1356), named in `npc.dat` for the style they're weak to; a wielded melee weapon turns 1356's 30 ticks into a fight.
RANGED_FORM = 1355
MELEE_FORM = 1356
IMMUNE_FORMS = set([RANGED_FORM, MELEE_FORM])
MOTHER_IDS = [1348, 1349, 1350, 1351, 1352, 1353, 1354, 1355, 1356]
TIERS = [
    Record({'suffix': 'blast', 'level': 59}),
    Record({'suffix': 'bolt', 'level': 35}),
    Record({'suffix': 'strike', 'level': 13}),
]


def spell_tier(magic):
    for t in TIERS:
        if magic >= t.level:
            return t.suffix
    return None


def by_ids(ids):
    return npcs.query().where(lambda n: n.id in ids and not n.targets_another_player()).nearest()


def mother():
    return by_ids(MOTHER_IDS)


def junior():
    return by_ids([DAGANNOTH_JR])


def dose_item():
    return ([item for item in inventory.items() if any([p.id == item.id for p in PRAYER_DOSES])] or [None])[0]


def cavern_boss_present():
    return mother() is not None or junior() is not None


def casting_gear_ready():
    gear = equipment.items()
    if not any(['staff' in (item.name or '').lower() for item in gear]):
        return False
    for item in gear:
        bonus = ITEM_BONUS_DB.get(item.id)
        if bonus is not None and bonus.magic_attack < 0:
            return False
    return True


def best_food():
    pack = inventory.items()
    for food in BOSS_FOOD:
        found = ([item for item in pack if item.id == food.id and not item.noted] or [None])[0]
        if found:
            return found
    return None


def drink_dose():
    before = prayer.points()
    dose = dose_item()
    if dose is None or not dose.interact('Drink'):
        return False
    result = yield from execution.delay_until_ticks(lambda: prayer.points() > before, 3)
    return result


def fill_prayer():
    while not prayer.full():
        drank = yield from drink_dose()
        if not drank:
            return False
    return True


def ready_to_summon():
    while should_top_up_eat(skills.effective('hitpoints'), skills.level('hitpoints')):
        before = skills.effective('hitpoints')
        food = best_food()
        if food is None or not food.interact('Eat'):
            return False
        healed = yield from execution.delay_until_ticks(lambda: skills.effective('hitpoints') > before, 3)
        if not healed:
            return False
    if not casting_gear_ready() or best_food() is None:
        return False
    result = yield from fill_prayer()
    return result


def top_up(log):
    return_value = yield from ready_to_summon()
    return return_value


# Why: at stage 4 this queues the junior and at stage 5 the mother; neither respawns on its own, so it's how a death resumes.
def poke_jossik(log, protection=None):
    """Talk to Jossik to queue the next dagannoth."""
    _w2 = yield from traversal.walk_resilient(HD_TILE.JOSSIK, radius=3, attempts=4, timeout_ms=120000, log=log)
    if not (_w2):
        return False
    yield from settle_scene()
    ready = yield from ready_to_summon()
    if not ready:
        log('need casting gear, boss food and full prayer before talking to Jossik')
        return False
    if protection is not None:
        hold_protection(protection._kind)
        yield from protection.hold()
        if not protection.up():
            return False
    status = yield from reach.entity_op(lambda: npcs.query().name('Jossik').nearest(), 'Talk-to', lambda: chat_dialog.is_open() or chat_dialog.can_continue(), what='Jossik', log=log)
    if status != 'done':
        return False
    yield from drive_dialog([], log)
    return True


# Why: `horror_dagannoth_jr4` has no `ai_*player2`, so it runs the default melee AI at `damagetype=stab_style`; Protect from Melee zeroes it and Protect from Missiles does nothing.
# Why: the mother melees in `opplayer2` and ranges in `applayer2`, and `ai_applayer2` puts her back on melee once missiles are protected, so missiles forces her onto the single-figure style.
# Why: alternating prayers only wins if the flip lands every tick, and eating spends the tick's one action, so hold one prayer.
PROTECT = {
    'melee': Record({'name': 'protect from melee', 'level': 43}),
    'missiles': Record({'name': 'protect from missiles', 'level': 40}),
}


# Why: the shared upkeep (`Sustain` when the loop eats, and the engine between steps) raises the module's declared prayer, which under the mother is the wrong one and drops Missiles.
def point_upkeep_at(kind):
    """Point the shared prayer upkeep at the protection this fight holds."""
    current = quest_prayer_state.current
    if current and current.protect != kind:
        _merged3 = {}
        for _k, _v in (current._fields if isinstance(current, Record) else current).items():
            _merged3[_k] = _v
        for _k, _v in {'protect': kind}.items():
            _merged3[_k] = _v
        quest_prayer_state.current = Record(_merged3)


class Protection:
    def __init__(self, kind):
        self.arms = 0
        self._kind = kind
        self._prayer = PROTECT[kind].name
        self.usable = skills.level('prayer') >= PROTECT[kind].level

    def up(self):
        return prayer.active(self._prayer)

    def hold(self):
        """Cheap when already up: `Prayer.set` reads the varp and returns."""
        if not self.usable or prayer.points() <= 0 or self.up():
            return
        raised = yield from prayer.set(self._prayer, True)
        if raised:
            self.arms += 1

    def active(self):
        return (self._kind if self.up() else 'none')

    def clear(self):
        yield from prayer.set(self._prayer, False)


def low_on_prayer_dose():
    """A dose to drink, when the bar is nearly out and there is one."""
    if prayer.points() > PRAYER_FLOOR:
        return None
    return ([item for item in inventory.items() if item.id in PRAYER_POTION_IDS] or [None])[0]


CAST_TICKS = 5
# Why: eat at a tuna's worth of damage; waiting for a shark's worth spends the margin a bad 30 ticks eats through.
EAT_AT_MISSING = 12


def hungry():
    max_ = skills.level('hitpoints')
    return max_ > 0 and skills.effective('hitpoints') <= max(max_ * 0.6, max_ - EAT_AT_MISSING)


# Why: the server runs one op per tick and drops the rest, so it's one action per tick in the order pray, eat, cast.
# Why: eating first spends every damaged tick on food and the prayer never re-arms; prayer is a no-op once the varp says it's up, so it goes first.
def fight_loop(plan, log):
    """Run one fight to its win condition."""
    prayers = Protection(plan.protect)
    if not prayers.usable:
        log(f'need Prayer {PROTECT[plan.protect].level} for the {plan.what}')
        return False
    point_upkeep_at(plan.protect)
    # Prayer first, tab second. Whatever is already attacking doesn't wait for an interface.
    if plan.target():
        hold_protection(plan.protect)
        yield from prayers.hold()
    # The spellbook root is only walkable once its tab is built, so open it before the first form change.
    yield from game.open_side_tab(MAGIC_TAB)
    game.set_auto_retaliate(False)
    state = Record({'handed_over': False, 'next': None})
    try:
        result = yield from _fight_rounds(plan, prayers, state, log)
    except Exception as e:
        hold_protection(None)
        game.set_auto_retaliate(True)
        if not state.handed_over:
            if state.next:
                yield from state.next.clear()
            yield from prayers.clear()
        raise e
    hold_protection(None)
    game.set_auto_retaliate(True)
    if not state.handed_over:
        if state.next:
            yield from state.next.clear()
        yield from prayers.clear()
    return result


def _fight_rounds(plan, prayers, state, log):
    casts = 0
    refused = 0
    last_tick = -1
    last_cast = -CAST_TICKS
    reported = -1
    swings = 0
    meleeing = -1
    starting = True
    for i in range(plan.guard):
        if plan.won():
            log(f'the {plan.what} is dead ({casts} casts, {swings} melee attacks, {prayers.arms} prayer re-arms)')
            if plan.handover:
                point_upkeep_at(plan.handover)
                state.next = Protection(plan.handover)
                hold_protection(plan.handover)
                yield from state.next.hold()
                filled = yield from fill_prayer()
                if not state.next.up() or not filled:
                    result = yield from leave_for_supplies(log)
                    return result
                state.handed_over = True
            return True
        now = game.tick()
        if now == last_tick:
            yield from execution.delay_ticks(1)
            continue
        last_tick = now
        target = plan.target()
        if not target:
            poked = yield from poke_jossik(log, prayers)
            if not poked:
                return False
            starting = False
            yield from execution.delay_ticks(plan.summon_delay)
            continue
        if now - reported >= 40:
            reported = now
            log(f"{plan.what}: form {target.id} hp={skills.effective('hitpoints')}/{skills.level('hitpoints')}" + f' prayer={prayers.active()} ({prayer.points()}) casts={casts} swings={swings}')
        hold_protection(plan.protect)
        if not prayers.up():
            if prayer.points() <= 0:
                drank = yield from drink_dose()
                if not drank:
                    result = yield from leave_for_supplies(log)
                    return result
            yield from prayers.hold()
            if not prayers.up():
                result = yield from leave_for_supplies(log)
                return result
            yield from execution.delay_ticks(1)
            continue
        if starting:
            starting = False
            filled = yield from fill_prayer()
            if best_food() is None or not casting_gear_ready() or not filled:
                result = yield from leave_for_supplies(log)
                return result
        elif should_drink(prayer.points(), prayer.max()) and dose_item():
            drank = yield from drink_dose()
            if not drank:
                result = yield from leave_for_supplies(log)
                return result
            continue
        if hungry():
            food = best_food()
            if food is None or not food.interact('Eat'):
                result = yield from leave_for_supplies(log)
                return result
            yield from execution.delay_ticks(1)
            continue
        if plan.melee is not None and plan.melee(target):
            # Already swinging at this form: the op stands, so don't re-target.
            if target.index == meleeing and game.facing() == ('npc', target.index):
                yield from execution.delay_ticks(1)
                continue
            if target.interact('Attack'):
                meleeing = target.index
                swings += 1
            else:
                refused += 1
                if refused >= 5:
                    log(f'could not attack form {target.id} — the weapon is not wielded')
                    return False
            yield from execution.delay_ticks(1)
            continue
        meleeing = -1
        element = plan.element(target)
        if element and now - last_cast >= CAST_TICKS:
            if game.cast_on_npc(element, target):
                last_cast = now
                casts += 1
                refused = 0
            else:
                refused += 1
                if refused >= 5:
                    # A cast that never selects is silent: no message, no animation.
                    log(f'could not select {element} — magic level or runes short')
                    return False
        yield from execution.delay_ticks(1)
    return plan.won()


def fight_junior(log):
    """Kill the junior. It only becomes attackable on the 4th tick of its spawn."""
    magic = skills.level('magic')
    tier = spell_tier(magic)
    if not tier:
        log(f'magic {magic} cannot cast any combat spell')
        return False
    _result7 = yield from fight_loop(Record({
        'what': 'dagannoth junior',
        'target': junior,
        'element': lambda *_args: f'Wind {tier}',
        'won': lambda: mother() is not None,
        'summon_delay': 6,
        'protect': 'melee',
        'handover': 'missiles',
        'guard': 3000,
    }), log)
    return _result7


def _mother_won():
    here = game.tile()
    return inventory.count_by_id(HD_ID.CASKET) > 0 or (here is not None and here.z >= 9984)


# Why: 2 of her 6 forms take no damage from a magic loadout, so the loop prays through those 30 ticks; the 4 elemental windows clear 120 hp in a cycle and a half.
def fight_mother(log):
    """Kill the Dagannoth mother."""
    magic = skills.level('magic')
    tier = spell_tier(magic)
    if not tier:
        log(f'magic {magic} cannot cast any combat spell')
        return False
    melee = any(['staff' in (item.name or '').lower() for item in equipment.items()])

    def _fn8(npc):
        form = FORM_ELEMENT.get(npc.id)
        if not form and not (npc.id in IMMUNE_FORMS):
            log(f'unexpected dagannoth form {npc.id}')
        return (f'{form} {tier}' if form else None)
    _result8 = yield from fight_loop(Record({
        'what': 'Dagannoth mother',
        'target': mother,
        'melee': lambda npc: melee and npc.id == MELEE_FORM,
        'element': _fn8,
        'won': _mother_won,
        'summon_delay': 8,
        'protect': 'missiles',
        'guard': 6000,
    }), log)
    return _result8

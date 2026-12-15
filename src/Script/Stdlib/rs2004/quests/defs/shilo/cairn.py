"""Ported from rs2b0t's src/bot/api/ai/quests/defs/shilo/cairn.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog
from rs2004.game import skills
from rs2004.items import inventory
from rs2004.messages import game_messages
from rs2004.quests.defs.shilo.areas import SV_ITEM, SV_LOC, SV_TILE
from rs2004.quests.defs.shilo.journal import SHILO_QUEST
from rs2004.quests.defs.shilo.scene import drive_until, held_id, here, prompt_loc, settle_scene, use_on_loc
from rs2004.tabs import quests

__all__ = ['leave_bervirius_tomb', 'search_bervirius_dolmen', 'CRAFT_TRIES', 'craft_verdict', 'craft_failure', 'craft_bone_beads', 'craft_dead_beads', 'craft_bone_key', 'deliver_corpse']

YES_CRAWL = ['Yes Please, I can think of nothing nicer!']
YES_NOTES = ["Yes, I'll make some notes."]


def enter_bervirius_tomb(log):
    """Crawling in needs the tattered scroll read; the pack routes over the log bridge."""
    if here() == 'berviriusTomb':
        return True
    ok = yield from prompt_loc(Record({
        'name': SV_LOC.WELL_STACKED_ROCKS,
        'op': 'Search',
        'near': SV_TILE.WELL_STACKED_ROCKS,
        'prefer': YES_CRAWL,
        'expect': lambda: here() == 'berviriusTomb',
    }), log)
    if ok:
        yield from settle_scene()
    return ok


def leave_bervirius_tomb(log):
    if here() != 'berviriusTomb':
        return True
    ok = yield from prompt_loc(Record({
        'name': SV_LOC.HANDHOLDS,
        'op': 'Climb',
        'near': SV_TILE.HANDHOLDS,
        'expect': lambda: here() != 'berviriusTomb',
    }), log)
    if ok:
        yield from settle_scene()
    return ok


# Why: The first search gives three items and sets `used_dolmen_paper`; later searches request papyrus and charcoal.
def search_bervirius_dolmen(log):
    """Search the Bervirius dolmen."""
    if held_id(SV_ITEM.SWORD_POMMEL.id) > 0 or held_id(SV_ITEM.BONE_BEADS.id) > 0 or held_id(SV_ITEM.DEAD_BEADS.id) > 0:
        return True
    _w1 = yield from enter_bervirius_tomb(log)
    if not (_w1):
        return False
    _result2 = yield from prompt_loc(Record({
        'name': SV_LOC.BERVIRIUS_DOLMEN,
        'op': 'Search',
        'near': SV_TILE.BERVIRIUS_DOLMEN,
        'prefer': YES_NOTES,
        'expect': lambda: held_id(SV_ITEM.SWORD_POMMEL.id) > 0,
    }), log)
    return _result2


CRAFT_TRIES = 3
# Why: the engine drops an item-on-item use without a word while the player is delayed, and the wire comes from `smithing_anvil`, which adds the wire and then `p_delay(2)`s, so a use sent the tick the wire lands does nothing.
CRAFT_ANSWER_TICKS = 3
# Why: each craft answers a level it lacks with "You need a Crafting level..." and an unread scroll or unsearched door with a "not ... sure" line, which no resend passes.
def CRAFT_REFUSED(text):
    return any([part in text.lower() for part in ["you need", "not really sure", "not quite sure"]])


def craft_verdict(made, refused, target_held, tries):
    """After one use: done, send the use again, or stop and say why."""
    if made:
        return 'made'
    return ('stop' if refused or not target_held or tries >= CRAFT_TRIES else 'retry')


def craft_failure(what, tries, pages, said, level, gate, target, target_held):
    """Why a craft failed: the pages and game lines it raised, the Crafting level against the content's gate, and whether the item is still held."""
    pages = (' / '.join(pages) if len(pages) > 0 else 'no page came up')
    said = (' / '.join(said) if len(said) > 0 else 'none')
    return f'{what} after {tries} use(s): pages {pages}; game lines {said}; ' + f"Crafting {level} (the content wants {gate}); {target} {('still held' if target_held else 'not held')}"


def use_item_on_item(craft, log):
    def made():
        return held_id(craft.want.id) > 0

    if made():
        return True
    mark = game_messages.mark()
    pages = []

    def note():
        for text in chat_dialog.texts():
            if text and not (text in pages):
                pages.append(text)

    def refused():
        return any([CRAFT_REFUSED(text) for text in pages]) or game_messages.saw_since(mark, CRAFT_REFUSED)

    tries = 0
    while True:
        source = ([item for item in inventory.items() if item.id == craft.source.id] or [None])[0]
        target = ([item for item in inventory.items() if item.id == craft.target.id] or [None])[0]
        if not source:
            log(f'{craft.what}: no {craft.source.name} in the pack')
            return False
        if target:
            tries += 1
            if source.use_on(target):
                def _fn3():
                    note()
                    return made() or chat_dialog.is_open() or chat_dialog.can_continue()
                answered = yield from execution.delay_until_ticks(_fn3, CRAFT_ANSWER_TICKS)
                if answered and not made():
                    def _fn4():
                        note()
                        return made()
                    yield from drive_until(_fn4, [], log, 10000)
        verdict = craft_verdict(made(), refused(), held_id(craft.target.id) > 0, tries)
        if verdict == 'made':
            return True
        if verdict == 'stop':
            log(craft_failure(craft.what, tries, pages, [m.text for m in game_messages.since(mark)], skills.effective('crafting'), craft.gate, craft.target.name, held_id(craft.target.id) > 0))
            return False


def craft_bone_beads(log):
    return use_item_on_item(Record({
        'source': SV_ITEM.CHISEL,
        'target': SV_ITEM.SWORD_POMMEL,
        'want': SV_ITEM.BONE_BEADS,
        'gate': 15,
        'what': 'the pommel did not become beads',
    }), log)


def craft_dead_beads(log):
    """Refused until the crumpled scroll has been read, whatever the Crafting level."""
    return use_item_on_item(Record({
        'source': SV_ITEM.BRONZE_WIRE,
        'target': SV_ITEM.BONE_BEADS,
        'want': SV_ITEM.DEAD_BEADS,
        'gate': 16,
        'what': 'the beads were not wired (the crumpled scroll read)',
    }), log)


def craft_bone_key(log):
    """Refused until the carved doors have been searched, whatever the Crafting level."""
    return use_item_on_item(Record({
        'source': SV_ITEM.CHISEL,
        'target': SV_ITEM.BONE_SHARD,
        'want': SV_ITEM.BONE_KEY,
        'gate': 20,
        'what': "the shard did not become a key (the door's Search sets the bit)",
    }), log)


def deliver_corpse(log):
    """The quest ends by laying Rashiliyia beside her son on the Bervirius dolmen."""
    _w4 = yield from enter_bervirius_tomb(log)
    if not (_w4):
        return False
    _result6 = yield from use_on_loc(SV_ITEM.RASH_CORPSE.id, Record({'name': SV_LOC.BERVIRIUS_DOLMEN, 'near': SV_TILE.BERVIRIUS_DOLMEN}), [], lambda: quests.status(SHILO_QUEST) == 'complete', log)
    return _result6

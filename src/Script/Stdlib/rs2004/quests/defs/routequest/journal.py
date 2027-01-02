"""Journal oracle for In Search of the Myreque.

Port of the progress rules extracted from
Server/content/scripts/quests/quest_routequest/scripts/routequest_journal.rs2
and the journal mapping in 274bot/crates/script/paths/289/routequest.json.
"""

import _core
from rs2004 import execution
from rs2004.game import reader
from rs2004.quests.defs.routequest.areas import MEMBERS, RQ_QUEST, RQ_STAGE
from rs2004.quests.engine.types import QuestProgress
from rs2004.quests.journal_text import normalize_journal as normalize
from rs2004.tabs import quests

__all__ = ['STAGE_LINES', 'parse_routequest_journal', 'reset_routequest_progress', 'read_routequest_progress']

# The journal is cumulative: earlier paragraphs stay on the page, so the most advanced match is tested first.
# Needles avoid punctuation that sits next to a colour tag, because normalising a tag leaves a space behind.
STAGE_LINES = [
    ['quest complete!', RQ_STAGE.COMPLETE],
    ['climbed out of the basement', RQ_STAGE.SPOKE_TO_STRANGER],
    ['where i first met that double crossing', RQ_STAGE.SPOKE_TO_STRANGER],
    ['climbed up the ladder in the inn basement', RQ_STAGE.FOUND_EXIT],
    ['went through the secret wall', RQ_STAGE.DISCOVERED_WALL],
    ['he says i can get into the basement', RQ_STAGE.TOLD_EXIT_ROUTE],
    ['i killed the hell hound', RQ_STAGE.SAVED_MYREQUE],
    ['while talking to veliaf a mist cloud appeared', RQ_STAGE.AMBUSH],
    ['i have to try and kill the hell hound', RQ_STAGE.AMBUSH],
    ['vanstrom killed sani and harold then summoned a hell hound', RQ_STAGE.AMBUSH],
    ['i tried talking to veliaf', RQ_STAGE.ENTER_CUTSCENE],
    ['i met veliaf', RQ_STAGE.INTRODUCED_VELIAF],
    ['i entered an underground area', RQ_STAGE.ENTERED_UNDERGROUND],
    ['i need to find the entrance', RQ_STAGE.ANSWERED_QUESTIONS],
    ['asked me to answer some questions', RQ_STAGE.FOUND_GUARD],
    ['borrowed the boat and travelled', RQ_STAGE.ENTERED_HOLLOWS],
    ['but i can use his', RQ_STAGE.BOATMAN_REPAIRED],
    ["i've persuaded the boatman", RQ_STAGE.BOATMAN_AGREED],
    ["won't take me to the myreque", RQ_STAGE.SPOKE_TO_BOATMAN],
    ['weapons i need to collect are', RQ_STAGE.STARTED],
    ['i can start this quest by talking to a stranger', RQ_STAGE.NOT_STARTED],
]


def _member_flags(lines):
    """Member bits from the coloured journal list: done names are prefixed with @str@."""
    raw = (lines if isinstance(lines, str) else ' '.join(lines)).lower()
    flags = set()
    for member in MEMBERS:
        needle = '@str@' + member.name.lower()
        # The journal spells Polmafi's surname Fredygris; accept either in case the text is corrected.
        alt = '@str@polmafi fredygris'
        if needle in raw or (member.key == 'polmafi' and alt in raw):
            flags.add('met-' + member.key)
    return flags


def _flags(text, lines):
    flags = _member_flags(lines)
    if 'introduced myself to all the members now' in text:
        flags.add('all-introduced')
    if 'i killed the hell hound' in text:
        flags.add('hellhound-defeated')
    return flags


def parse_routequest_journal(lines):
    """QuestProgress for the journal lines, or None when nothing matched."""
    text = normalize(lines)
    for needle, stage in STAGE_LINES:
        if needle in text:
            return QuestProgress(stage, _flags(text, lines))
    return None


# A read taken while a main modal is up comes back empty, and every box/mesbox blanks the next one.
_last_read = [None]


def reset_routequest_progress():
    _last_read[0] = None


def read_routequest_progress():
    status = quests.status(RQ_QUEST)
    if status == 'complete':
        _last_read[0] = QuestProgress(RQ_STAGE.COMPLETE, set(['all-introduced', 'hellhound-defeated']))
        return _last_read[0]
    if status == 'not_started':
        _last_read[0] = QuestProgress(RQ_STAGE.NOT_STARTED, set())
        return _last_read[0]
    if status != 'in_progress':
        return _last_read[0]
    lines = yield from quests.journal(RQ_QUEST)
    progress = parse_routequest_journal(lines)
    if reader.modals().main != -1:
        _core.close_interfaces()
        yield from execution.delay_ticks(1)
    if progress is not None:
        _last_read[0] = progress
        return progress
    return _last_read[0]

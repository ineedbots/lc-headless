"""Quest step constructors from rs2b0t's engine/questSteps.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.quests.engine.types import quest_step
from rs2004.catalogs.record import Record


def custom_step(name, run):
    return quest_step('custom', name=name, run=run)


def talk_to(stop):
    return quest_step('talk', stop=stop)


def wait_step(reason):
    return quest_step('wait', reason=reason)


def prepare_item(item, count=1):
    return quest_step('wait', reason=f'gather {item} for the quest', prepare_items=[Record({'item': item, 'count': count})])


def wait_for_journal():
    return wait_step('quest journal not loaded')


def journal_step(journal):
    if journal == 'complete':
        return quest_step('done')
    if journal == 'unknown':
        return wait_for_journal()
    return None


def decide_journal_stage(snap, decide_stage, missing_stage='quest stage not readable'):
    journal = journal_step(snap.journal)
    if journal:
        return journal
    stage = snap.progress.stage if snap.progress is not None else snap.stage
    return wait_step(missing_stage) if stage is None else decide_stage(snap, stage)

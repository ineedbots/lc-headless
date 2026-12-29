# rs2004.quests.engine.queue: which quest runs next, and the queue's rows.

from typing import Callable, Mapping, Optional, Sequence

from rs2004.quests.types import PlayerState, QuestEligibility, QuestRecord

class QueueRow:
    id: str
    name: str
    status: str
    reasons: list[str]
    def __init__(self, id: str = '', name: str = '', status: str = 'UNKNOWN', reasons: Optional[list[str]] = None) -> None: ...

def next_quest(order: Sequence[str], picked: set[str], elig: Mapping[str, QuestEligibility], parked: set[str]) -> Optional[str]: ...

def training_short(record: QuestRecord, player: PlayerState) -> int: ...
def next_to_prepare(order: Sequence[str], record: Callable[[str], Optional[QuestRecord]], player: PlayerState, can_prepare: Callable[[str], bool]) -> Optional[str]: ...
def queue_rows(order: Sequence[str], picked: set[str], elig: Mapping[str, QuestEligibility], parked: set[str], running_id: Optional[str]) -> list[QueueRow]: ...

from typing import Any, Callable, Optional, Sequence
from __builtins__ import Tile, Wait
from rs2004.catalogs.record import Record
from rs2004.quests.engine.types import QuestModule, QuestProgress, QuestSnapshot

def decide(snap: QuestSnapshot) -> Record: ...
def twig_prep(snap: QuestSnapshot) -> Optional[Record]: ...
grandtree: QuestModule

# rs2004.quests.gear: the loadout AIOQuester resolved for the quests.

from typing import Any

class _QuestLoadout:
    current: Any

quest_loadout: _QuestLoadout

def quest_worn_gear(snap: Any) -> dict[str, str]: ...

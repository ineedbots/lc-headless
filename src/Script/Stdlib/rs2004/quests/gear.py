"""The loadout AIOQuester resolved for the quests: rs2b0t's api/ai/quests/gear.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.quests._rune_legs import quest_rune_legs

__all__ = ['quest_loadout', 'quest_worn_gear']


class _QuestLoadout:
    def __init__(self):
        self.current = None


quest_loadout = _QuestLoadout()



def quest_worn_gear(snap):
    worn = {key: value for key, value in quest_loadout.current.worn.items()} if quest_loadout.current is not None else {}
    name = worn.get('legs')
    if name and name.lower() in ['rune platelegs', 'rune plateskirt']:
        legs = quest_rune_legs(snap, name)
        if legs is not None:
            worn['legs'] = legs.name
    return worn

"""Persist abandoned trail suppression across delegated fighter restarts."""

import _core
from rs2004.clues import SolveClue


class LevelerClue(SolveClue):
    def __init__(self, host, owner):
        super().__init__(host)
        self.owner = owner

    def can_loot(self, clue_id, tile):
        if self.owner._session.memory.cooldowns.get('clue:' + str(clue_id), 0) > _core.step_time():
            return False
        return super().can_loot(clue_id, tile)

    def execute(self):
        yield from super().execute()
        if self.abandoned_clue_id is not None and self.status == 'abandoned':
            self.owner._session.memory.cooldowns['clue:' + str(self.abandoned_clue_id)] = _core.step_time() + 30 * 60000
            self.owner._save()

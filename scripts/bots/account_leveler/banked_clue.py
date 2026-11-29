"""Solve one eligible banked trail before returning to ordinary training."""

from rs2004.clues import SolveClue, SolveClueHost


class BankedClue(TaskBot):
    def on_start(self):
        self.food = self.settings.str('food', 'Lobster')
        self.solve_clue = SolveClue(SolveClueHost(log=self.log, set_status=self.clue_status,
                                  is_food=lambda name: name.lower() == self.food.lower(),
                                  food_name=lambda: self.food, food_withdraw=lambda: 12,
                                  enabled=lambda: True, discard_abandoned=True))
        self.add(self.solve_clue)

    def clue_status(self, status):
        self.status = status
        if status in ['clue solved', 'clue abandoned']:
            self.request_finish(status)

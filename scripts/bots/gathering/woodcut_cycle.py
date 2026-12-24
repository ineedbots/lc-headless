"""TickWoodcutter timing from rs2b0t a34b2a1c (MIT, see thirdparty/rs2b0t)."""


class WoodcutCycle:
    """One batch in flight. Times are milliseconds, intervals are server ticks."""

    def __init__(self):
        self.key = None
        self.seen = -1
        self.approach = -100
        self.sent = None
        self.due = 0
        self.quiet_until = 0
        self.recovery = 0
        self.streak = 0
        self.batches = 0
        self.misses = 0
        self.fletches = 0
        self.last_batch = None
        self.gaps = []
        self.last_xp = -1
        self.last_gain = -1
        self.resyncs = 0
        self.working = False

    def observe(self, anim):
        if anim == 1248:
            self.fletches += 1
        if self.sent is not None and (anim == 1248 or 867 <= anim <= 879):
            self.acked = True

    def reset(self, tick):
        if self.sent is not None:
            self.quiet_until = max(self.quiet_until, self.at + 1800)
            self.due = max(self.due, self.sent + 4)
        self.sent = None
        self.due = max(self.due, tick + 1)

    def dispatched(self, tick, now, xp):
        if self.last_batch is not None:
            self.gaps = (self.gaps + [tick - self.last_batch])[-10:]
        self.last_batch = tick
        self.batches += 1
        self.sent = tick
        self.at = now
        self.xp = xp
        self.acked = False

    def step(self, tick, now, gap, age, key, adjacent, anim, xp):
        if tick == self.seen:
            return
        elapsed = tick - self.seen
        skipped = self.seen >= 0 and elapsed > 1
        if xp != self.last_xp or elapsed > 8 or tick < self.seen:
            self.last_gain = tick
            self.last_xp = xp
        self.seen = tick
        self.working = 867 <= anim <= 879
        if tick - max(self.last_gain, self.recovery) >= 100:
            self.reset(tick)
            self.recovery = tick + 100
            self.streak = 0
        if skipped or gap < 200 or gap > 1200 or age > 250:
            self.resyncs += 1
            self.reset(tick)
            if tick >= self.recovery:
                return
        if key != self.key:
            self.key = key
            self.approach = -100
            self.reset(tick)
        if key is None:
            return

        working = 867 <= anim <= 879
        if self.sent is not None:
            if xp > self.xp or working or anim == 1248:
                self.acked = True
            if self.acked and tick >= self.sent + 3:
                self.sent = None
                self.streak = 0
            elif tick >= self.sent + 4 and now - self.at > 1800:
                self.sent = None
                self.misses += 1
                self.streak += 1
                self.quiet_until = now + 1800
                self.recovery = tick + (100 if self.streak >= 3 else 12)
                if self.streak >= 3:
                    self.streak = 0
            else:
                return

        if not adjacent or tick < self.recovery:
            if not working and tick - self.approach >= 8:
                self.approach = tick
                return 'chop'
        # Active chopping confirms the server accepted the target outside local reach.
        if (adjacent or working) and tick >= self.recovery and tick >= self.due and now >= self.quiet_until:
            return 'batch'

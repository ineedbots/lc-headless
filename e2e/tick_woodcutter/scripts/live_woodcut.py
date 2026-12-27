"""Check three-tick batches, carrier retention and recovery after a full pack on local 289."""
import json
import _core
from bots.tick_woodcutter import TickWoodcutter, SETTINGS
from bots.gathering import woodcut_kit as kit


class LiveWoodcut(TickWoodcutter):
    def on_start(self):
        self.sample = None
        self.filled = False
        self.banked = False
        self.rate = 0
        yield from TickWoodcutter.on_start(self)

    def loop(self):
        xp = skills.xp('woodcutting')
        now = _core.step_time()
        if self.sample is None and xp > self.start_xp and self.cycle.batches > 0:
            self.sample = (now, xp)
        if self.sample is not None and not self.filled:
            elapsed = now - self.sample[0]
            # Harvests are random even with perfect batches. A longer fixed sample tests sustained
            # throughput without letting a few failed rolls decide the 80,000 XP/hour benchmark.
            if elapsed >= (15000 if self.bank_mode else 900000):
                self.rate = int((xp - self.sample[1]) * 3600000 / elapsed)
                assert 3 in self.cycle.gaps and self.rate > 0
                if not self.bank_mode:
                    assert self.rate >= 80000, f'Drop rate below 80000 XP/hr: {self.rate}'
                assert inventory.contains('Knife') and kit.carrier(self.active) is not None
                # The last batch may still have a queued drop or fletch receipt.
                # Stop issuing batches, settle those effects, then fill only free slots.
                yield from execution.delay_ticks(3)
                for attempt in range(3):
                    if inventory.is_full():
                        break
                    chat.command('give willow_logs ' + str(inventory.free()))
                    yield from execution.delay_until_ticks(inventory.is_full, 5)
                assert inventory.is_full(), 'full-pack setup did not settle after three attempts'
                self.filled = True
                self.before = self.cycle.batches
                self.fill_xp = skills.xp('woodcutting')
                self.log(f'Full pack, sampled XP/hr {self.rate}')
        if self.filled and self.cycle.batches >= self.before + 4 and xp > self.fill_xp:
            assert inventory.free() > 0 and inventory.contains('Knife') and kit.carrier(self.active) is not None
            if self.bank_mode:
                assert self.banked
            log('E2E_RESULT ' + json.dumps({'case': 'bk' if self.bank_mode else 'dp', 'name': game.my_name(),
                'passed': True, 'xp_per_hour': self.rate, 'batches': self.cycle.batches, 'gaps': self.cycle.gaps,
                'misses': self.cycle.misses, 'xp': xp - self.start_xp}))
            stop_account()
            return
        yield from TickWoodcutter.loop(self)
        if self.filled and self.status == 'Banking' and inventory.used() <= 3:
            self.banked = True


SCHEMA = SETTINGS.copy()
SCHEMA['e2e_case'] = SettingDef('string', 'dp', 'Case')
SCHEMA['e2e_infinite_run'] = SettingDef('boolean', False, 'Infinite run')

BOT = define_bot(name='LiveWoodcut', create=LiveWoodcut, settings_schema=SCHEMA)

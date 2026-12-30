# Withdraws bones from the nearest bank and buries them, until the bank has none: rs2b0t's BoneBurier (MIT, see
# thirdparty/rs2b0t).

import _core
from rs2004.execution import event_signal

TUTORIAL_BONES_ID = 2530

SETTINGS = {
    'bone_name': SettingDef('string', 'Bones', 'Bone name (exact)', help='the exact bank item to withdraw and bury, e.g. Bones, Big bones, or Dragon bones'),
    'fast_bank': SettingDef('boolean', True, 'Instant bank leg', help='withdraw and close together after Item mode is confirmed; retry a missed withdrawal through the confirmed route'),
}


class BoneBurier(LoopingBot):
    loop_delay = 600

    def on_start(self):
        self.bone_name = self.settings.str('bone_name', 'Bones').strip() or 'Bones'
        self.fast_bank = self.settings.bool('fast_bank', True)
        self.burials = 0
        self.trips = 0
        self.status = 'starting'
        self.xp_start = skills.xp('prayer')
        self.bank_exhausted = False
        self.empty_bank_reads = 0
        self.log(f"BoneBurier; withdrawing and burying exact item '{self.bone_name}'")

    def loop(self):
        if self.bone_count() > 0:
            yield from self.bury_load()
            return
        yield from self.restock()

    def bones(self):
        wanted = self.bone_name.lower()
        return [item for item in inventory.items() if item.id != TUTORIAL_BONES_ID and not item.noted
                and item.name is not None and item.name.lower() == wanted]

    def bone_count(self):
        return sum([item.count for item in self.bones()])

    def on_progress_report(self):
        return {
            'Status': self.status,
            'Buried': self.burials,
            'Trips': self.trips,
            'Prayer xp': skills.xp('prayer') - self.xp_start,
            'Pack': self.bone_count(),
        }

    def bury_load(self):
        if bank.is_open():
            closed = yield from bank.close(3000)
            if not closed:
                self.log('bank did not close; retrying')
                return

        self.status = f'burying {self.bone_name}'
        in_flight = -1
        last_count = self.bone_count()
        progress_at = _core.step_time()
        deadline = progress_at + 60000
        while _core.step_time() < deadline:
            if event_signal.pending() or self.bone_count() == 0:
                return
            rows = self.bones()
            buryable = [item for item in rows if 'bury' in [op.lower() for op in item.actions()]]
            if not buryable:
                self.request_finish(f"'{self.bone_name}' has no Bury action")
                return
            candidates = [item for item in buryable if item.slot != in_flight]
            next_bone = candidates[0] if candidates else buryable[0]
            if not next_bone.interact('Bury'):
                self.request_finish(f"'{self.bone_name}' Bury action was refused")
                return
            in_flight = next_bone.slot
            yield from execution.delay(100)
            remaining = self.bone_count()
            if remaining < last_count:
                self.burials += last_count - remaining
                last_count = remaining
                in_flight = -1
                progress_at = _core.step_time()
            elif _core.step_time() - progress_at >= 10000:
                self.log(f"burying '{self.bone_name}' made no progress; retrying")
                return

    def restock(self):
        if self.bank_exhausted:
            yield from self.finish_complete()
            return

        self.status = 'opening nearest bank'
        opened = yield from banking.bank_nearest(lambda name: True, common_junk=False, log=lambda m: self.log(f'  {m}'))
        if not opened:
            self.log('could not open a bank; retrying')
            return
        loaded = yield from execution.delay_until(lambda: bank.loaded(), 3000)
        if not loaded:
            self.empty_bank_reads += 1
            if self.empty_bank_reads >= 3:
                self.log(f"bank stayed empty; no exact item '{self.bone_name}' remains.")
                yield from self.finish_complete()
                return
            self.log('bank contents are not ready; retrying')
            return
        self.empty_bank_reads = 0

        selected = yield from bank.set_note_mode(False)
        if not selected:
            self.log('bank item mode was not acknowledged; retrying')
            return
        if self.fast_bank:
            stocked = yield from self.fast_restock()
            if stocked:
                return
            if not bank.is_open():
                reopened = yield from banking.bank_nearest(lambda name: True, common_junk=False, log=self.log)
                if not reopened:
                    self.log('could not reopen the bank; retrying')
                    return
                ready = yield from bank.wait_ready()
                if not ready:
                    return
                selected = yield from bank.set_note_mode(False)
                if not selected:
                    return
        wanted = self.bone_name.lower()
        banked = [item for item in bank.items() if item.id != TUTORIAL_BONES_ID and item.name is not None and item.name.lower() == wanted]
        if len(banked) == 0:
            yield from self.finish_complete()
            return
        item = banked[0]

        ops = item.actions()
        op = withdraw_op(ops, 'all') or withdraw_op(ops, '10') or withdraw_op(ops, '1')
        if op is None:
            self.status = 'withdraw failed'
            self.request_finish(f"'{item.name}' has no usable Withdraw action")
            return

        self.status = f'withdrawing {item.name}'
        id = item.id
        before = inventory.count_by_id(id)
        banked_before = bank.count_by_id(id)
        if not bank.withdraw_by_id(id, op):
            self.log(f"could not {op} '{item.name}'; retrying")
            return
        landed = yield from execution.delay_until(lambda: inventory.count_by_id(id) > before, 4000)
        if landed:
            withdrawn = inventory.count_by_id(id) - before
            self.bank_exhausted = withdrawn >= banked_before
            self.trips += 1
            self.log(f'bank trip {self.trips}: withdrew {withdrawn} {item.name}')
        else:
            self.log(f"withdrawal of '{item.name}' made no progress; retrying")

    def fast_restock(self):
        if not bank.is_open() or not bank.loaded():
            return False
        wanted = self.bone_name.lower()
        rows = [item for item in bank.items() if item.id != TUTORIAL_BONES_ID and item.name is not None and item.name.lower() == wanted]
        if len(rows) != 1:
            return False
        item = rows[0]
        op = withdraw_op(item.actions(), 'all')
        if op is None:
            return False
        before = inventory.count_by_id(item.id)
        stock = item.count
        if not bank.withdraw_by_id(item.id, op):
            return False
        _core.close_interfaces()
        landed = yield from execution.delay_until(lambda: inventory.count_by_id(item.id) > before, 1500)
        if not landed or not any(['bury' in [op.lower() for op in bone.actions()] for bone in self.bones() if bone.id == item.id]):
            self.log('instant bank missed; using the confirmed route')
            return False
        if bank.is_open():
            yield from bank.close()
        withdrawn = inventory.count_by_id(item.id) - before
        self.bank_exhausted = withdrawn >= stock
        self.trips += 1
        self.log(f'instant bank trip {self.trips}: withdrew {withdrawn} {item.name}')
        return True

    def finish_complete(self):
        self.status = 'complete'
        if bank.is_open():
            yield from bank.close()
        self.request_finish(f"bank is out of exact item '{self.bone_name}'; complete.")


BOT = define_bot(
    name='BoneBurier',
    create=BoneBurier,
    description='Bank-standing Prayer trainer — withdraws full loads of an exact bone name and buries them until the bank is empty',
    category='Prayer',
    tags=['prayer', 'bones', 'banking', 'afk'],
    settings_schema=SETTINGS,
)

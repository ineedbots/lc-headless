"""Bounded quest failure evidence and recovery reports from rs2b0t 8210032 (MIT)."""

import time

from rs2004.catalogs.record import Record
from rs2004.dialogue import chat_dialog
from rs2004.game import game
from rs2004.items import equipment, inventory


class QuestIncidents:
    """One active incident per quest; recovery requires journal progress."""

    def __init__(self, host):
        self.host = host
        self.observations = {}
        self.incidents = {}
        self.steps = {}
        self.traces = {}
        self.sequence = 0

    def enabled(self):
        return callable(getattr(self.host, 'report_quest', None))

    def observe(self, id, snap):
        if not self.enabled():
            return
        current = Record({'journal': snap.journal, 'stage': snap.stage,
                          'flags': set(snap.progress.flags) if snap.progress else set()})
        self.observations[id] = current
        incident = self.incidents.get(id)
        if not incident or incident.event.status != 'open':
            return
        base = incident.baseline
        advanced = base and ((base.journal not in ['unknown', 'complete'] and current.journal == 'complete')
                            or (base.journal == 'not_started' and current.journal == 'in_progress')
                            or (base.stage is not None and current.stage is not None and current.stage > base.stage)
                            or (base.stage == current.stage and any([flag not in base.flags for flag in current.flags])))
        if advanced:
            self.report(id, f'quest journal advanced to {current.journal}, stage {current.stage}', 'recovered')
            self.incidents.pop(id, None)
        elif not base or base.journal == 'unknown' or (base.stage is None and current.stage is not None):
            incident.baseline = current

    def trace(self, id, step, ok, ms, dialogue=None, trade=None):
        if not self.enabled():
            return
        entries = self.traces.get(id, [])
        entries.append({'step': step[:180], 'ok': bool(ok), 'ms': ms,
                        'dialogue_mismatch': dialogue, 'trade_timeout': trade})
        self.traces[id] = entries[-12:]

    def evidence(self, id, engine):
        try:
            tile = game.tile()
            observation = self.observations.get(id)
            return {
                'tile': {'x': tile.x, 'z': tile.z, 'level': tile.level} if tile else None,
                'journal': observation.journal if observation else None,
                'flags': [flag[:80] for flag in list(observation.flags)[:32]] if observation else [],
                'inventory': [[item.id, item.count] for item in inventory.items()[:28]],
                'equipment': [[item.id, item.count] for item in equipment.items()[:14]],
                'bank_known': engine._bank_known, 'bank': list(engine._last_bank_id_counts.items())[:512],
                'bank_item_types': len(engine._last_bank_id_counts),
                'dialogue': [line[:180] for line in chat_dialog.texts()[:8]],
                'options': [line[:180] for line in chat_dialog.options()[:8]],
                'no_progress': engine._no_progress_count, 'attempts': engine._tracker.attempts(),
                'step_elapsed_ms': engine._tracker.elapsed(time.time() * 1000) if engine._tracker.attempts() else 0,
                'restarts': engine._restart_counts.get(id, 0), 'parks': engine._park_counts.get(id, 0),
                'trace': list(self.traces.get(id, [])),
            }
        except Exception:
            return {'unavailable': True, 'trace': list(self.traces.get(id, []))}

    def report(self, id, reason, status='open', step=None, evidence=None, engine=None):
        if not self.enabled():
            return
        previous = self.incidents.get(id)
        if previous and previous.event.status in [status, 'blocked']:
            return
        try:
            if previous:
                event = Record({key: getattr(previous.event, key) for key in previous.event.keys()})
                event.status = status
                event.evidence = {key: value for key, value in previous.event.evidence.items()}
                event.evidence['outcome'] = reason[:240]
                previous.event = event
            else:
                self.sequence += 1
                observation = self.observations.get(id)
                event = Record({'quest': id, 'stage': observation.stage if observation else None,
                                'step': (step or self.steps.get(id) or reason)[:180],
                                'reason': reason[:240], 'status': status,
                                'occurrence': str(time.time()) + ':' + str(self.sequence),
                                'evidence': evidence if evidence is not None else (self.evidence(id, engine) if engine else {})})
                event.evidence = event._fields['evidence']
                self.incidents[id] = Record({'event': event, 'baseline': observation})
            self.host.report_quest(event)
        except Exception as error:
            self.host.log('quest failure report unavailable: ' + str(error)[:240])

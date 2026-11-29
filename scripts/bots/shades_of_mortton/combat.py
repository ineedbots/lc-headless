"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/combat.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal

from rs2004.catalogs.record import Record

__all__ = ['PRAYER_POTIONS', 'CombatSupport']

from bots.shades_of_mortton.policy import FOOD
from rs2004.mortton.route import in_catacombs
from bots.shades_of_mortton.supply import held
PRAYER_POTIONS = [
    Record({'id': 2434, 'doses': 4}),
    Record({'id': 139, 'doses': 3}),
    Record({'id': 141, 'doses': 2}),
    Record({'id': 143, 'doses': 1}),
]
MELEE = 'Protect from Melee'


class CombatSupport:
    _running = None
    _owned = False
    _dose = None

    def __init__(self, supply, enabled):
        self._supply = supply
        self._enabled = enabled

    def protected(self):
        return self._enabled() and prayer.max() >= 43 and prayer.points() > 0 and prayer.active(MELEE)

    def maintain(self):
        # Sustain can re-enter while another action waits; only one upkeep runs.
        if self._running:
            return True
        self._running = True
        try:
            result = yield from self._upkeep()
        except Exception as error:
            self._running = False
            raise error
        self._running = False
        return result

    def stand_down(self):
        yield from self._disable()

    def _disable(self):
        _c4 = self._owned
        if _c4:
            _w5 = yield from prayer.set(MELEE, False)
            _c4 = _w5
        if _c4:
            self._owned = False

    def _settle_dose(self):
        dose = self._dose
        if not dose:
            return True

        def changed():
            return held(dose.id) == dose.count - 1 and held(dose.next) == dose.next_count + 1 and prayer.points() > dose.points

        yield from execution.delay_until(lambda: changed() or event_signal.pending(), 3000)
        verified = changed()
        if verified or not event_signal.pending():
            self._dose = None
        return verified

    def _restore(self):
        index = ([_i for _i, potion in enumerate(PRAYER_POTIONS) if held(potion.id) > 0] or [-1])[0]
        if index < 0:
            return True
        id = PRAYER_POTIONS[index].id
        _v6 = PRAYER_POTIONS[index + 1].id if index + 1 < len(PRAYER_POTIONS) else None
        next_ = (_v6 if _v6 is not None else 229)
        item = ([item for item in inventory.items() if item.id == id] or [None])[0]
        if not item:
            return False
        self._dose = Record({'id': id, 'next': next_, 'count': held(id), 'next_count': held(next_), 'points': prayer.points()})
        if not (item.interact('Drink')):
            self._dose = None
            return False
        _result7 = yield from self._settle_dose()
        return _result7

    def _upkeep(self):
        if event_signal.pending():
            return False
        _c8 = not self._dose
        if not _c8:
            _w9 = yield from self._settle_dose()
            _c8 = _w9
        restored = _c8
        if event_signal.pending():
            return False
        _w10 = yield from self._supply.heal()
        if not (_w10) or event_signal.pending():
            return False
        danger = game.in_combat() or in_catacombs()
        if self._enabled() and prayer.max() >= 43 and danger:
            if restored and prayer.points() <= 8:
                restored = yield from self._restore()
            if event_signal.pending():
                return False
            if restored and prayer.available(MELEE) and not prayer.active(MELEE):
                self._owned = True
                yield from prayer.set(MELEE, True)
        else:
            yield from self._disable()
        if event_signal.pending() or skills.effective('hitpoints') <= 33:
            return False
        return restored and danger and self.protected() or held(FOOD) >= ((1 if game.in_combat() else 2))

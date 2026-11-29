"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/loot.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal

from rs2004.catalogs.record import Record

__all__ = ['LootProcessor']

from bots.shades_of_mortton.loot_policy import ALCH_VALUES, loot_baseline
from bots.shades_of_mortton.supply import counts, held
COINS = 995
NATURE = 561
FIRE = 554


class LootProcessor:
    _cast = None

    def __init__(self, supply):
        self._supply = supply

    def _settle(self):
        cast = self._cast
        if not cast:
            return True

        def changed():
            return held(cast.id) == cast.count - 1 and held(COINS) == cast.coins + cast.value and held(NATURE) == cast.nature - 1 and held(FIRE) == cast.fire - 5

        yield from execution.delay_until(lambda: changed() or event_signal.pending(), 4000)
        verified = changed()
        if verified or not event_signal.pending():
            self._cast = None
        if verified:
            yield from execution.delay_ticks(5)
        return verified

    def process(self, before, alch):
        if event_signal.pending():
            return False
        _c1 = self._cast
        if _c1:
            _w2 = yield from self._settle()
            _c1 = not (_w2)
        if _c1:
            alch = False
        if event_signal.pending():
            return False
        baseline = loot_baseline(before, counts(), set([item.id for item in equipment.items()]))
        attempt = 0
        while alch and attempt < 28:
            if event_signal.pending():
                return False
            if skills.effective('magic') < 55 or held(NATURE) < 1 or held(FIRE) < 5:
                break
            item = ([item for item in inventory.items() if not item.noted and held(item.id) > ((baseline.get(item.id) if baseline.get(item.id) is not None else 0)) and ((ALCH_VALUES.get(item.id) if ALCH_VALUES.get(item.id) is not None else 0)) >= 1000] or [None])[0]
            _c3 = not item
            if not _c3:
                _w4 = yield from game.open_side_tab(6)
                _c3 = not (_w4)
            if _c3:
                break
            if event_signal.pending():
                return False
            self._cast = Record({
                'id': item.id,
                'count': held(item.id),
                'coins': held(COINS),
                'nature': held(NATURE),
                'fire': held(FIRE),
                'value': ALCH_VALUES.get(item.id),
            })
            if not (game.cast_on_item('High Level Alchemy', item)):
                self._cast = None
                break
            _w5 = yield from self._settle()
            if not (_w5):
                break
            attempt += 1
        if event_signal.pending():
            return False
        _result6 = yield from self._supply.sell_loot(baseline)
        return _result6

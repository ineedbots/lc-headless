"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/serum.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal

from rs2004.catalogs.record import Record

__all__ = ['prepare_serum']

from rs2004.quests.defs.mortton.areas import SM_ID, SM_TILE
from rs2004.quests.defs.mortton.supplies import fill_vial, make_ashes
from rs2004.quests.defs.mortton.town import identify_tarromin, mix_serum, mix_unfinished, take_vial
from bots.shades_of_mortton.supply import held
fires = set()
LOOSE_LOGS = [1511, 1521, 1519, 1517, 1515, 1513]


def local_ashes_available(s):
    if held(SM_ID.ASHES) or s in fires:
        return True
    if ground_items.query().where(lambda item: item.id == SM_ID.ASHES).within(12).nearest():
        return True
    return held(SM_ID.TINDERBOX) > 0 and any([held(id) > 0 for id in LOOSE_LOGS])


def local_ashes(s):
    def nearby():
        return ground_items.query().where(lambda item: item.id == SM_ID.ASHES).within(12).nearest()

    if not nearby():
        _w1 = yield from s.walk(SM_TILE.TOWN)
        if not (_w1):
            return False
        if not (s in fires):
            tinder = ([item for item in inventory.items() if item.id == SM_ID.TINDERBOX] or [None])[0]
            logs = ([item for item in inventory.items() if item.id in LOOSE_LOGS] or [None])[0]
            if not tinder or not logs:
                s.log('Local serum needs ashes or one loose log and a tinderbox')
                return False
            if not (tinder.use_on(logs)):
                return False
            fires.add(s)
        for tick in range(300):
            if not (not nearby()):
                break
            _c2 = event_signal.pending()
            if not _c2:
                _w3 = yield from s.combat_ready()
                _c2 = not (_w3)
            if _c2:
                return False
            yield from execution.delay_ticks(1)
    if event_signal.pending():
        return False
    fires.discard(s)
    ashes = nearby()
    _c4 = not not ashes and ashes.interact('Take')
    if _c4:
        _w5 = yield from execution.delay_until(lambda: held(SM_ID.ASHES) > 0, 5000)
        _c4 = _w5
    return _c4


def prepare_serum(s, banked=True):
    if event_signal.pending():
        return False
    if banked:
        _w8 = yield from s.bank()
        _c7 = not (_w8)
        if not _c7:
            _w9 = yield from s.load_tools()
            _c7 = not (_w9)
        _c6 = _c7
        if not _c6:
            _w10 = yield from s.load_food()
            _c6 = not (_w10)
        if _c6:
            return False
        for id in [
            SM_ID.TARROMIN_UNF,
            SM_ID.TARROMIN,
            SM_ID.UNID_TARROMIN,
            SM_ID.ASHES,
            SM_ID.VIAL_WATER,
            SM_ID.VIAL_EMPTY,
        ]:
            yield from s.take(id, 1, True)
        yield from bank.close()
    elif inventory.free() < 4:
        s.log('Need four free slots to make serum in Mortton')
        return False
    elif not local_ashes_available(s):
        s.log('Local serum needs ashes or one loose log and a tinderbox; returning for supplies')
        return False

    def herb():
        return held(SM_ID.TARROMIN_UNF) + held(SM_ID.TARROMIN) + held(SM_ID.UNID_TARROMIN)

    if not herb():
        _w11 = yield from s.walk(SM_TILE.TOWN)
        if not (_w11):
            return False
        s.log('Obtaining tarromin from afflicted villagers for permanent shop access')
        game.set_auto_retaliate(True)
        for tick in range(6000):
            if not (not herb()):
                break
            _c12 = event_signal.pending()
            if not _c12:
                _w13 = yield from s.combat_ready()
                _c12 = not (_w13)
            if _c12:
                return False
            drop = ground_items.query().where(lambda item: item.id == SM_ID.UNID_TARROMIN or item.id == SM_ID.TARROMIN).within(15).nearest()
            if drop:
                drop.interact('Take')
                yield from execution.delay_until(lambda: herb() > 0, 5000)
            elif not game.in_combat() and tick % 5 == 0:
                npc = npcs.query().name('Afflicted').action('Attack').where(lambda npc: not npc.targets_another_player()).within(18).nearest()
                if npc:
                    npc.interact('Attack')
            yield from execution.delay_ticks(1)
        if not herb():
            return False
    _c14 = held(SM_ID.UNID_TARROMIN)
    if _c14:
        _w15 = yield from identify_tarromin(s.log)
        _c14 = not (_w15)
    if _c14:
        return False
    _c16 = not held(SM_ID.ASHES)
    if _c16:
        _w17 = yield from ((make_ashes(1, 0)(s.log) if banked else local_ashes(s)))
        _c16 = not (_w17)
    if _c16:
        return False
    if not held(SM_ID.TARROMIN_UNF):
        if not held(SM_ID.VIAL_WATER):
            _c18 = not held(SM_ID.VIAL_EMPTY)
            if _c18:
                _w19 = yield from take_vial(s.log)
                _c18 = not (_w19)
            if _c18:
                return False
            _w20 = yield from fill_vial(s.log)
            if not (_w20):
                return False
        _w21 = yield from mix_unfinished(s.log)
        if not (_w21):
            return False
    _w22 = yield from mix_serum(s.log)
    return _w22 and inventory.count_by_id(SM_ID.SERUM3) > 0

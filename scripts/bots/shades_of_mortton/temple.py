"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/temple.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.execution import event_signal
from rs2004.messages import game_messages

import math
import _core
from rs2004.catalogs.record import Record

__all__ = ['Temple']

from rs2004.quests.defs.mortton.areas import SM_ID, SM_LOC_ID, SM_NPC, SM_TILE, is_temple_wall
from rs2004.quests.defs.mortton.supplies import perm_serum_vial_id, serum_vial_id
from rs2004.quests.defs.mortton.temple import altar_lit, altar_unlit, light_altar, material_sets, sanctify_serum, temple_repaired, temple_resources, temple_sanctity
from rs2004.quests.defs.mortton.town import builders_order, drive_once, shop_at_razmire, talk_villager
from bots.shades_of_mortton.policy import BATCH, COIN_TARGET, OIL, OLIVE, oil_doses, should_start_wall
from bots.shades_of_mortton.supply import counts, held, Supplies
from bots.shades_of_mortton.serum import prepare_serum
MIN_PRICE = {960: 1, 1941: 3, 3420: 2, 3424: 2}


class Temple:
    resupply_reason = ''
    _cured = False
    _temporary_until = 0

    def __init__(self, supply, ready=None):
        if ready is None:
            ready = lambda: supply.combat_ready()
        self._supply = supply
        self._ready = ready

    def _build(self, target, local=False):
        _w1 = yield from self._supply.walk(SM_TILE.TEMPLE_INSIDE, 0)
        if not (_w1):
            return False
        idle = 0
        current = None
        for tick in range(4000):
            _c2 = event_signal.pending()
            if not _c2:
                _w3 = yield from self._ready()
                _c2 = not (_w3)
            if _c2:
                return False
            if ((altar_lit() or altar_unlit() if local else temple_repaired() >= 100)) and temple_sanctity() >= target:
                return True
            if chat_dialog.can_continue():
                yield from chat_dialog.continue_()
            if temple_resources() == 0 and material_sets() == 0:
                return False
            _v4 = locs.query().where(lambda loc: is_temple_wall(loc.id)).action('Repair').within(8).nearest()
            wall = (_v4 if _v4 is not None else locs.query().where(lambda loc: is_temple_wall(loc.id)).action('Reinforce').within(8).nearest())
            if not wall:
                return False
            op = ('Repair' if ('Repair' in wall.actions()) else 'Reinforce')
            next_ = f'{wall.tile().x},{wall.tile().z}:{op}'
            idle += 1
            if should_start_wall(current, next_, game.animating(), game.in_combat(), idle):
                if not (wall.interact(op)):
                    return False
                current = next_
                idle = 0
            if tick % 100 == 0:
                self._supply.log(f'Temple {temple_repaired()}%, sanctity {temple_sanctity()}%, resources {temple_resources()}%')
            yield from execution.delay_ticks(1)
        return False

    def _materials(self, local=False):
        reserve = (3 + ((0 if oil_doses(counts(), OLIVE) else 1)) if local else 0)
        sets = min((2 if local else 6), ((inventory.free() - reserve - ((0 if held(SM_ID.SWAMP_PASTE) else 1))) // 2))
        if sets <= 0:
            return False
        _result5 = yield from self._shop(builders_order(sets))
        return _result5

    def ensure_access(self):
        self.resupply_reason = ''
        _w6 = yield from self._wake()
        if _w6:
            return True
        if event_signal.pending() or serum_vial_id() is not None or perm_serum_vial_id() is not None:
            return False
        _w7 = yield from prepare_serum(self._supply, False)
        if _w7:
            _result8 = yield from self._wake()
            return _result8
        if not event_signal.pending() and serum_vial_id() is None and perm_serum_vial_id() is None and not any([held(id) > 0 for id in [SM_ID.ASHES, 1511, 1521, 1519, 1517, 1515, 1513]]):
            self.resupply_reason = 'serum ingredients exhausted'
        return False

    def _wake(self):
        s = self._supply
        _w9 = yield from s.walk(SM_TILE.RAZMIRE)
        if not (_w9):
            return False
        afflicted = npcs.query().name(SM_NPC.RAZMIRE_AFFLICTED).within(12).nearest()
        local_cure = self._cured or _core.step_time() < self._temporary_until
        # His shared appearance cannot prove this character received access.
        if not local_cure and perm_serum_vial_id() is not None:
            result = yield from self._apply_permanent()
            return result
        if not local_cure and serum_vial_id() is not None:
            result = yield from self._apply_temporary()
            return result
        if afflicted:
            op = ([op for op in afflicted.actions() if ('talk' in op.lower())] or [None])[0]
            if not op or not (afflicted.interact(op)):
                return False
            _w10 = yield from execution.delay_until(lambda: chat_dialog.can_continue() or chat_dialog.is_open(), 5000)
            if not (_w10):
                return False
            yield from drive_once(['Ok'], s.log)
        if npcs.query().name(SM_NPC.RAZMIRE).within(12).nearest():
            return True
        if perm_serum_vial_id() is not None:
            _result11 = yield from self._apply_permanent()
            return _result11
        if serum_vial_id() is None:
            return False
        _result12 = yield from talk_villager(SM_NPC.RAZMIRE, SM_NPC.RAZMIRE_AFFLICTED, SM_TILE.RAZMIRE, ['Ok'], s.log)
        return _result12

    def _apply_temporary(self):
        id = serum_vial_id()
        vial = ([item for item in inventory.items() if item.id == id] or [None])[0]
        npc = npcs.query().name(SM_NPC.RAZMIRE, SM_NPC.RAZMIRE_AFFLICTED).within(12).nearest()
        if id is None or not vial or not npc:
            return False
        before = held(id)
        if not vial.use_on(npc):
            return False
        received = yield from execution.delay_until(lambda: held(id) < before or event_signal.pending(), 8000)
        if not received or event_signal.pending() or held(id) >= before:
            return False
        # Server access lasts 200 ticks; expire locally early without reading hidden flags.
        self._temporary_until = _core.step_time() + 90000
        yield from execution.delay_ticks(2)
        if chat_dialog.is_open() or chat_dialog.can_continue():
            result = yield from drive_once(['Ok'], self._supply.log)
            return result
        return True

    def _shop(self, order):
        _w13 = yield from self._wake()
        if not (_w13):
            return False

        before = game_messages.mark()
        bought = yield from shop_at_razmire(order)(self._supply.log)
        minimum = sum([max(0, item.qty - held(item.id)) * MIN_PRICE.get(item.id, 1) for item in order.items])
        if not bought and not event_signal.pending() and (held(SM_ID.COINS) < minimum or game_messages.saw_since(before, "you don't have enough coins")):
            self.resupply_reason = 'coins for temple supplies exhausted'
        return bought

    def _apply_permanent(self):
        s = self._supply
        _w14 = yield from s.walk(SM_TILE.RAZMIRE)
        if not (_w14):
            return False
        id = perm_serum_vial_id()
        vial = ([item for item in inventory.items() if item.id == id] or [None])[0]
        npc = npcs.query().name(SM_NPC.RAZMIRE, SM_NPC.RAZMIRE_AFFLICTED).within(12).nearest()
        if not vial or not npc or id is None:
            return False
        before = held(id)
        if not (vial.use_on(npc)):
            return False
        _w15 = yield from execution.delay_until(lambda: chat_dialog.can_continue() or chat_dialog.is_open(), 5000)
        if not (_w15):
            return False
        already = any([('already used the permanent serum' in text.lower()) for text in reader.chat_modal_texts()])
        _w16 = yield from drive_once(['Ok'], s.log)
        if not (_w16):
            return False
        self._cured = already or held(id) < before
        return self._cured

    def oil(self):
        s = self._supply
        _w19 = yield from s.bank()
        _c18 = not (_w19)
        if not _c18:
            _w20 = yield from s.load_tools()
            _c18 = not (_w20)
        _c17 = _c18
        if not _c17:
            _w21 = yield from s.load_food(4)
            _c17 = not (_w21)
        if _c17:
            return False
        _w22 = yield from s.take(995, min(COIN_TARGET, bank.count_by_id(995)))
        if not (_w22):
            return False
        for id in [SM_ID.PLANK, SM_ID.LIMESTONE_BRICK]:
            yield from s.take(id, min(4, bank.count_by_id(id)), True)
        yield from s.take(SM_ID.SWAMP_PASTE, min(100, bank.count_by_id(SM_ID.SWAMP_PASTE)), True)
        serum = ([id for id in [3416, 3417, 3418, 3419, 3408, 3410, 3412] if bank.count_by_id(id) > 0] or [None])[0]
        if serum is not None:
            yield from s.take(serum, 1)
        olive_slots = min(8, max(0, inventory.free() - 4))
        for id in OLIVE:
            qty = min(olive_slots, bank.count_by_id(id))
            _c23 = qty
            if _c23:
                _w24 = yield from s.take(id, qty)
                _c23 = not (_w24)
            if _c23:
                return False
            olive_slots -= qty
        yield from bank.close()
        _w25 = yield from s.walk(SM_TILE.RAZMIRE)
        if not (_w25):
            return False
        _w26 = yield from self._wake()
        if not (_w26):
            if perm_serum_vial_id() is None and serum_vial_id() is None:
                _result27 = yield from prepare_serum(s)
                return _result27
            return False
        _result28 = yield from self._sanctify()
        return _result28

    def local_oil(self, doses):
        self.resupply_reason = ''
        if event_signal.pending():
            return False
        _w29 = yield from self._supply.clear_vials()
        if not (_w29):
            return False
        if oil_doses(counts()) >= doses:
            _w31 = yield from self._supply.combine(OIL)
            _c30 = _w31
            if _c30:
                _w32 = yield from self._supply.clear_vials()
                _c30 = _w32
            return _c30
        _result33 = yield from self._sanctify(doses)
        return _result33

    def _stock_oil(self, target):
        missing = target - oil_doses(counts()) - oil_doses(counts(), OLIVE)
        qty = min(math.ceil(missing / 3), inventory.free() - 3)
        _c34 = qty > 0
        if _c34:
            _w35 = yield from self._shop(Record({
            'op': 'Trade-General-Store',
            'asks': ['general store'],
            'items': [Record({'id': 3424, 'name': 'Olive oil(3)', 'qty': held(3424) + qty})],
        }))
            _c34 = not (_w35)
        if _c34:
            return False
        _c37 = oil_doses(counts(), OLIVE) > 0
        if _c37:
            _w38 = yield from self._supply.combine(OLIVE)
            _c37 = _w38
        _c36 = _c37
        if _c36:
            _w39 = yield from self._supply.clear_vials()
            _c36 = _w39
        return _c36

    def _sanctity_target(self, target):
        remaining = target - oil_doses(counts())
        spent = 0
        for item in inventory.items():
            index = ([_i for _i, id in enumerate(OLIVE) if id == item.id] or [-1])[0]
            if index < 0:
                continue
            remaining -= 4 - index
            if remaining <= 0:
                return math.ceil(10 + spent * 0.9)
            spent += 4 - index
        return math.ceil(10 + spent * 0.9)

    def _ignite(self):
        for tick in range(120):
            _c40 = event_signal.pending()
            if not _c40:
                _w41 = yield from self._ready()
                _c40 = not (_w41)
            if _c40:
                return False
            if altar_lit():
                return True
            if chat_dialog.can_continue():
                yield from chat_dialog.continue_()
            if temple_sanctity() < 10:
                return False
            altar = altar_unlit()
            if not altar:
                return False
            if tick % 20 == 0 and not (altar.interact('Light')):
                return False
            yield from execution.delay_ticks(1)
        return False

    def _sanctify(self, target=None):
        s = self._supply
        before = oil_doses(counts())
        local = target is not None

        def enough():
            return (oil_doses(counts()) >= target if local else oil_doses(counts()) > before)

        for trip in range(16):
            _c42 = event_signal.pending()
            if not _c42:
                _w43 = yield from self._ready()
                _c42 = not (_w43)
            if _c42:
                return False
            _c44 = local
            if _c44:
                _w45 = yield from s.clear_vials()
                _c44 = not (_w45)
            if _c44:
                return False
            if local:
                _c46 = temple_resources() == 0 and material_sets() == 0 and (temple_sanctity() < 10 or (temple_repaired() < 100 or locs.query().where(lambda loc: loc.id == SM_LOC_ID.ALTAR_BROKEN).within(8).nearest()) and not altar_lit() and not altar_unlit())
                if _c46:
                    _w47 = yield from self._materials(True)
                    _c46 = not (_w47)
                if _c46:
                    return False
                _w49 = yield from self._stock_oil(target)
                _c48 = not (_w49)
                if not _c48:
                    _w50 = yield from s.walk(SM_TILE.TEMPLE_INSIDE, 0)
                    _c48 = not (_w50)
                if _c48:
                    return False
            serum = not self._cured and serum_vial_id() is not None
            repair = not local or temple_sanctity() < ((20 if serum else 10)) or not altar_lit() and not altar_unlit()
            _c51 = repair
            if _c51:
                _w52 = yield from self._build((self._sanctity_target(target) + ((20 if serum else 0)) if local else 55), local)
                _c51 = not (_w52)
            if _c51:
                _c53 = event_signal.pending()
                if not _c53:
                    _w54 = yield from self._ready()
                    _c53 = not (_w54)
                if _c53:
                    return False
                _w55 = yield from self._materials(local)
                if not (_w55):
                    return enough()
                continue
            _w56 = yield from ((self._ignite() if local else light_altar(s.log)))
            if not (_w56):
                return False
            if not self._cured and (serum or perm_serum_vial_id() is not None):
                _c57 = serum
                if _c57:
                    _w58 = yield from sanctify_serum(s.log)
                    _c57 = not (_w58)
                if _c57:
                    return False
                _w59 = yield from self._apply_permanent()
                if not (_w59):
                    return False
                if local:
                    continue
            if not local and oil_doses(counts(), OLIVE) == 0:
                qty = min(11, inventory.free())
                if qty <= 0:
                    return enough()
                _w60 = yield from self._shop(Record({
                    'op': 'Trade-General-Store',
                    'asks': ['general store'],
                    'items': [Record({'id': 3424, 'name': 'Olive oil(3)', 'qty': qty})],
                }))
                if not (_w60):
                    return enough()
                _w61 = yield from s.combine(OLIVE)
                if not (_w61):
                    return False
            _c62 = not local
            if _c62:
                _w63 = yield from s.walk(SM_TILE.TEMPLE_INSIDE, 0)
                _c62 = not (_w63)
            if _c62:
                return False
            for vial in range(28):
                _c64 = event_signal.pending()
                if not _c64:
                    _w65 = yield from self._ready()
                    _c64 = not (_w65)
                if _c64:
                    return False
                oil = ([item for item in inventory.items() if any([id == item.id for id in OLIVE])] or [None])[0]
                if not oil or temple_sanctity() < 10:
                    break
                _c66 = not altar_lit()
                if _c66:
                    _w67 = yield from ((self._ignite() if local else light_altar(s.log)))
                    _c66 = not (_w67)
                if _c66:
                    break
                fire = locs.query().where(lambda loc: loc.id == SM_LOC_ID.ALTAR_LIT).within(8).nearest()
                prev = oil_doses(counts())
                if not fire or not (oil.use_on(fire)):
                    return False
                _w68 = yield from execution.delay_until(lambda: oil_doses(counts()) > prev, 6000)
                if not (_w68):
                    break
                if local and enough():
                    break
            if event_signal.pending():
                return False
            if (enough() if local else oil_doses(counts()) - before >= BATCH * 4 or (oil_doses(counts(), OLIVE) == 0 and oil_doses(counts()) > before)):
                if local:
                    _w70 = yield from s.combine(OIL)
                    _c69 = _w70
                    if _c69:
                        _w71 = yield from s.clear_vials()
                        _c69 = _w71
                    return _c69
                yield from s.combine(OIL)
                return True
        return enough()

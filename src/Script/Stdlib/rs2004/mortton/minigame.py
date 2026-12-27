"""Ported from rs2b0t's src/bot/scripts/ShadesOfMortton/minigame.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004 import execution
from rs2004.geometry import Tile
from rs2004.game import game, skills, direct_navigator
from rs2004.items import inventory
from rs2004.entities import locs, npcs, ground_items
from rs2004.dialogue import chat_dialog
from rs2004.traversal import traversal
from rs2004.navigation import reachability
from rs2004.execution import event_signal
from rs2004.reach import find_scene_target

import math
from rs2004.catalogs.record import Record

__all__ = ['pyre_pillar', 'Minigame']

from rs2004.mortton.data import ID, SHADE_TIERS, chest_for_key, key_tier, spendable_keys
from rs2004.mortton.route import CAMPS, CAMP_AREAS, CHEST_ROOMS, MorttonRoute, PYRE_TILE, in_catacombs, inventory_counts
PYRES = [[3504, 3275, 3], [3507, 3272, 2], [3507, 3276, 0], [3508, 3275, 1]]


def pyre_pillar(tile, rotation):
    dx, dz = [[0, 3], [3, 0], [0, -1], [-1, 0]][rotation]
    return tile.translate(dx, dz)


def reward_id(id):
    return id == ID.COINS or key_tier(id) >= 0


def loc_at(id, tile):
    return locs.query().where(lambda loc: loc.id == id and loc.tile().equals(tile)).nearest()


class Minigame:
    _route = None
    _funeral = None
    _chest = None

    def __init__(self, log, upkeep):
        self._log = log
        self._upkeep = upkeep
        self.stats = Record({'kills': 0, 'burned': 0, 'chests': 0})
        self._route = MorttonRoute(log, upkeep)

    def _safe(self):
        if event_signal.pending():
            return False
        _w1 = yield from self._upkeep()
        if _w1:
            return True
        self._log('food upkeep requested retreat')
        yield from self.exit()
        return False

    def _take(self, id, tile=None):
        drop = ground_items.query().where(lambda item: item.id == id and (not tile or item.tile().equals(tile))).within(15).nearest()
        if not drop:
            return False
        before = inventory.count_by_id(id)
        _c2 = not not (drop.interact('Take'))
        if not (_c2):
            return _c2
        _result3 = yield from execution.delay_until(lambda: inventory.count_by_id(id) > before, 6000)
        return _result3

    def hunt(self, tier_index, limit):
        if tier_index < 0 or tier_index >= len(SHADE_TIERS):
            return False
        tier = SHADE_TIERS[tier_index]
        wanted = min(20, max(0, math.floor(limit)))
        _c4 = not tier or not wanted
        if not _c4:
            _w5 = yield from self._safe()
            _c4 = not (_w5)
        if _c4:
            return False
        if tier_index == 0:
            _w6 = yield from self.exit()
            if not (_w6):
                return False
        else:
            _w8 = yield from self._route.area(CAMP_AREAS[tier_index])
            if not (_w8):
                return False
        before = inventory.count_by_id(tier.remains)

        def reachable(tile):
            return reachability.can_reach(tile, max_steps=2048, adjacent_ok=True)

        def candidates():
            expected = tier
            def eligible(npc):
                return (npc.id == expected.shadow or npc.id == expected.shade) and not npc.targets_another_player() and reachability.can_reach(npc.tile(), max_steps=2048, adjacent_ok=True)
            return npcs.query().where(eligible).action('Attack').within(16)

        def attacker():
            return candidates().where(lambda npc: npc.targets_me()).nearest()

        def matches():
            return (attacker() if attacker() is not None else candidates().nearest())

        if not matches():
            if tier_index == 0:
                _w10 = yield from traversal.walk_resilient(CAMPS[0], radius=4, attempts=2, timeout_ms=180000, log=self._log)
                _c9 = _w10
            else:
                _w11 = yield from self._route.local(CAMPS[tier_index], 2)
                _c9 = _w11
            arrived = _c9
            if not arrived:
                return False
        game.set_auto_retaliate(True)
        for killed in range(wanted):
            _w12 = yield from self._safe()
            if not (_w12) or inventory.is_full():
                return False
            _w13 = yield from self._take(tier.remains)
            if _w13:
                self.stats.kills += 1
                continue
            target = matches()
            wait = 0
            while not target and wait < 24:
                _w14 = yield from self._safe()
                if not (_w14):
                    return False
                if wait == 12:
                    if tier_index == 0:
                        _w16 = yield from traversal.walk_resilient(CAMPS[0], radius=3, attempts=1, timeout_ms=30000, log=self._log)
                        _c15 = _w16
                    else:
                        _w17 = yield from self._route.local(CAMPS[tier_index], 2)
                        _c15 = _w17
                    arrived = _c15
                    if not arrived:
                        break
                    target = matches()
                    if target:
                        break
                yield from execution.delay_ticks(1)
                target = matches()
                wait += 1
            if not target:
                return inventory.count_by_id(tier.remains) > before
            index = target.index
            collected = False
            for tick in range(240):
                _w18 = yield from self._safe()
                if not (_w18):
                    return False
                _w19 = yield from self._take(tier.remains)
                if _w19:
                    collected = True
                    break
                live = ([npc for npc in npcs.all() if npc.index == index and (npc.id == tier.shadow or npc.id == tier.shade)] or [None])[0]
                if live and not reachable(live.tile()):
                    _v20 = matches()
                    live = (_v20 if _v20 is not None else None)
                    if not live:
                        return False
                    index = live.index
                active = attacker()
                if live and not live.targets_me() and active and active.index != index:
                    index = active.index
                    live = active
                if not live:
                    for wait in range(8):
                        if not (not collected):
                            break
                        _w21 = yield from self._safe()
                        if not (_w21):
                            return False
                        collected = yield from self._take(tier.remains)
                        if not collected:
                            yield from execution.delay_ticks(1)
                    break
                if live.targets_another_player():
                    return False
                dying = live.health == 0 and live.max_health > 0
                if (not game.in_combat() or tick % 8 == 0) and not dying and not (live.interact('Attack')):
                    return False
                yield from execution.delay_ticks(1)
            if not collected:
                return False
            self.stats.kills += 1
        return inventory.count_by_id(tier.remains) > before

    def _collect_reward(self):
        funeral = self._funeral
        if not funeral:
            return False
        for tick in range(25):
            if event_signal.pending():
                return False
            if chat_dialog.can_continue():
                _w22 = yield from chat_dialog.continue_()
                if not (_w22):
                    return False
                funeral.reward_until = max(funeral.reward_until, game.tick() + 52)
                yield from execution.delay_ticks(1)
                continue
            reward = ground_items.query().where(lambda item: reward_id(item.id) and item.tile().equals(funeral.pillar)).nearest()
            _c23 = reward
            if _c23:
                _w24 = yield from self._take(reward.id, funeral.pillar)
                _c23 = _w24
            if _c23:
                self._funeral = None
                self.stats.burned += 1
                return True
            if game.tick() >= funeral.reward_until:
                self._funeral = None
                return False
            yield from execution.delay_ticks(1)
        return False

    def cremate(self, tier_index):
        if tier_index < 0 or tier_index >= len(SHADE_TIERS):
            return False
        tier = SHADE_TIERS[tier_index]
        if not tier or event_signal.pending():
            return False
        _c25 = in_catacombs()
        if _c25:
            _w26 = yield from self.exit()
            _c25 = not (_w26)
        if _c25:
            return False
        if (self._funeral.lighting_xp if self._funeral is not None else None) is not None and (self._funeral.lighting_xp if self._funeral is not None else None) is not None and skills.xp('firemaking') > self._funeral.lighting_xp:
            self._funeral.burning = True
        if not (self._funeral.burning if self._funeral is not None else None) and inventory.count_by_id(ID.TINDERBOX) < 1:
            return False
        if not self._funeral and (inventory.count_by_id(ID.MAGIC_PYRE_LOGS) < 1 or inventory.count_by_id(tier.remains) < 1):
            return False
        _w27 = yield from traversal.walk_resilient(PYRE_TILE, radius=3, attempts=2, timeout_ms=180000, log=self._log)
        if not (_w27):
            return False
        if (self._funeral.burning if self._funeral is not None else None):
            _result28 = yield from self._collect_reward()
            return _result28
        if self._funeral and game.tick() >= self._funeral.expires:
            recovered = yield from self._collect_reward()
            if not recovered:
                self._funeral = None
            return recovered
        if not self._funeral:
            pyre = locs.query().where(lambda loc: loc.id == ID.PYRE_EMPTY and any([loc.tile().x == x and loc.tile().z == z for x, z, angle in PYRES])).nearest()
            logs = ([item for item in inventory.items() if item.id == ID.MAGIC_PYRE_LOGS] or [None])[0]
            if not pyre or not logs or event_signal.pending():
                return False
            tile = pyre.tile()
            angle = ([angle for x, z, angle in PYRES if x == tile.x and z == tile.z] or [0])[0]
            pillar = pyre_pillar(tile, angle)
            before = inventory.count_by_id(ID.MAGIC_PYRE_LOGS)
            if not (logs.use_on(pyre)):
                return False
            self._funeral = Record({
                'tile': tile,
                'pillar': pillar,
                'expires': game.tick() + 49,
                'remains': tier.remains,
                'burning': False,
                'lighting_xp': None,
                'reward_until': game.tick() + 104,
            })
            _w31 = yield from execution.delay_until(lambda: inventory.count_by_id(ID.MAGIC_PYRE_LOGS) < before and not not loc_at(ID.PYRE_LOGS, tile), 8000)
            if not (_w31):
                return False
        funeral = self._funeral
        if event_signal.pending():
            return False
        logs = loc_at(ID.PYRE_LOGS, funeral.tile)
        if logs:
            remains = ([item for item in inventory.items() if item.id == funeral.remains] or [None])[0]
            if not remains:
                return False
            before = inventory.count_by_id(funeral.remains)
            if not (remains.use_on(logs)):
                return False
            funeral.expires = game.tick() + 49
            _w32 = yield from execution.delay_until(lambda: inventory.count_by_id(funeral.remains) < before and not not loc_at(ID.PYRE_BONES, funeral.tile), 8000)
            if not (_w32):
                return False
        if event_signal.pending():
            return False
        bones = loc_at(ID.PYRE_BONES, funeral.tile)
        if not bones:
            if ground_items.query().where(lambda item: reward_id(item.id) and item.tile().equals(funeral.pillar)).nearest():
                _result33 = yield from self._collect_reward()
                return _result33
            return False
        xp = skills.xp('firemaking')
        funeral.lighting_xp = xp
        funeral.reward_until = game.tick() + 55
        if not (bones.interact('Light')):
            funeral.lighting_xp = None
            return False
        lit = yield from execution.delay_until(lambda: skills.xp('firemaking') > xp, 28000)
        if not lit:
            return False
        funeral.burning = True
        funeral.reward_until = game.tick() + 52
        _result34 = yield from self._collect_reward()
        return _result34

    def _finish_chest(self):
        if not self._chest:
            return False
        pending = self._chest
        for tick in range(16):
            if event_signal.pending():
                return False
            if chat_dialog.can_continue():
                _w35 = yield from chat_dialog.continue_()
                if not (_w35):
                    return False
            elif not chat_dialog.is_open() and inventory.count_by_id(pending.id) < pending.before and inventory.count_by_id(ID.SWAMP_PASTE) > pending.paste:
                self._chest = None
                self.stats.chests += 1
                return True
            yield from execution.delay_ticks(1)
        if not chat_dialog.is_open() or game.tick() - pending.started >= 80:
            self._chest = None
        self._log(f'chest acknowledgement missing: key {pending.id} {pending.before}->{inventory.count_by_id(pending.id)}, paste {pending.paste}->{inventory.count_by_id(ID.SWAMP_PASTE)}, dialogue={chat_dialog.is_open()}')
        return False

    def open_chests(self, minimum_tier=0):
        opened = False
        if self._chest:
            _w36 = yield from self._finish_chest()
            if not (_w36):
                return False
            opened = True
        for i in range(26):
            _w37 = yield from self._safe()
            if not (_w37):
                return False
            key = ([key for key in spendable_keys(inventory_counts()) if key_tier(key.id) >= minimum_tier] or [None])[0]
            if not key:
                return opened
            if inventory.free() < 5:
                return opened
            matching = chest_for_key(key.id)
            room = CHEST_ROOMS.get(key.id)
            _c39 = not matching or not room
            if not _c39:
                _w40 = yield from self._route.area(room.area)
                _c39 = not (_w40)
            _c38 = _c39
            if not _c38:
                _w41 = yield from self._route.local(room.tile, 1)
                _c38 = not (_w41)
            if _c38:
                self._log(f'chest route failed: key {key.id}, room {room}, at {game.tile()}')
                return False
            chest = yield from find_scene_target(lambda: loc_at(matching.chest_id, room.tile), 4)
            if not chest or event_signal.pending():
                self._log(f'chest unavailable: key {key.id}, target {room.tile}, at {game.tile()}')
                return False
            self._chest = Record({
                'id': key.id,
                'before': inventory.count_by_id(key.id),
                'paste': inventory.count_by_id(ID.SWAMP_PASTE),
                'started': game.tick(),
            })
            if not (chest.interact('Open')):
                self._chest = None
                self._log(f'chest refused Open: key {key.id}, at {game.tile()}')
                return False
            _w42 = yield from self._finish_chest()
            if not (_w42):
                return False
            opened = True
        return opened

    def pending(self):
        return self._funeral is not None or self._chest is not None

    def resume(self):
        if event_signal.pending():
            return False
        if self._chest:
            _result43 = yield from self._finish_chest()
            return _result43
        if self._funeral:
            _result44 = yield from self.cremate(([_i for _i, tier in enumerate(SHADE_TIERS) if tier.remains == (self._funeral.remains if self._funeral is not None else None)] or [-1])[0])
            return _result44
        return True

    def exit(self):
        return self._route.exit()

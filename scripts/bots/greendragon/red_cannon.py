"""Persistent red-dragon cannon service from rs2b0t 8210032 redCannon (MIT)."""

import time

from rs2004.geometry import Tile
from rs2004.settings import settings_store
from rs2004.hunting.logic import body_origin
from rs2004.navigation import reachability
from rs2004.quests.defs.dwarfcannon.areas import NULODION
from rs2004.quests.exec.primitives import goto_npc, talk_strict

PARTS = ['Cannon base', 'Cannon stand', 'Cannon barrels', 'Cannon furnace']
AMMO = 'Cannonball'
STAGES = [7, 8, 9, 6]
NAMESPACE = 'RedDragonCannon'


def now_ms():
    return time.time() * 1000


class RedCannon:
    def __init__(self, anchor, world, log):
        name = game.my_name()
        if not name:
            raise RuntimeError('Cannot identify the cannon owner.')
        self.key = name.lower()
        self.anchor, self.world, self.log = anchor, world, log
        self.site = settings_store.saved(NAMESPACE, self.key)
        if self.site is not None:
            site = self.site
            valid = isinstance(site, dict) and all([isinstance(site.get(key), int) and not isinstance(site.get(key), bool) for key in ['x', 'z', 'stage', 'world']])
            if not valid or site['stage'] < 0 or site['stage'] > 4 or anchor.distance_to(Tile(site['x'], site['z'])) > 24:
                raise RuntimeError('Invalid saved red-dragon cannon location.')
            if site['world'] != world and not site.get('decayed'):
                raise RuntimeError('Your deployed cannon is on world ' + str(site['world']) + '. Resume there.')
        self.setup_tile = None
        self.rejected = set()
        self.next_at = 0
        self.absent_since = 0
        self.fire_next = False
        self.loaded = False
        self.after_claim = False
        self.failed_claims = 0
        self.missed_parts = 0
        self.approach_attempts = 0
        self.setup_blocked = False

    def save(self, site):
        self.site = site
        settings_store.save(NAMESPACE, self.key, site)

    def stage(self, stage):
        if self.site and self.site['stage'] != stage:
            self.site['stage'] = stage
            self.save(self.site)
            self.missed_parts = 0

    def decay(self):
        if self.site:
            self.site['decayed'] = True
            self.save(self.site)

    def parts_needed(self):
        return PARTS[max(1, self.site['stage']) if self.site else 0:]

    def needs_reclaim(self):
        return bool(self.site and self.site.get('decayed'))

    def group_combat(self):
        return bool(self.site and self.site['stage'] == 4 and not self.needs_reclaim())

    def loc_at_site(self):
        site = self.site
        if site is None:
            return None
        return locs.query().where(lambda loc: loc.id in STAGES and loc.tile().level == 0 and loc.tile().x == site['x'] and loc.tile().z == site['z']).first()

    def pending_base(self):
        return self.site and self.site['stage'] == 0 and inventory.count(PARTS[0]) >= self.site.get('bases_before_setup', 1)

    def needs_bank(self):
        here = game.tile()
        if self.site and not self.needs_reclaim() and self.site['stage'] < 4 and here and self.anchor.distance_to(here) <= 22:
            loc = self.loc_at_site()
            if loc and not self.pending_base():
                self.stage(STAGES.index(loc.id) + 1)
        return self.after_claim or self.needs_reclaim() or (not self.loaded and inventory.count(AMMO) == 0) or any([inventory.count(part) == 0 for part in self.parts_needed()])

    def needs_service(self):
        here = game.tile()
        return here is not None and self.anchor.distance_to(here) <= 22 and not self.needs_bank() and (now_ms() >= self.next_at or not self.group_combat() or self.fire_next)

    def message(self, text):
        if text == 'Your cannon has decayed!':
            self.decay()
            self.log('Cannon decayed. Reclaiming from Nulodion on the bank trip.')
        elif text == 'You place the cannon base on the ground.' and self.site and self.site['stage'] == 0:
            self.stage(1)
        elif text == 'You cannot construct more than one Cannon at a time.':
            self.setup_blocked = True
        elif text.startswith('You load the cannon with ') and text.endswith(' cannonballs.') or text == 'The cannon is already full of ammo.':
            self.loaded, self.fire_next, self.next_at = True, True, 0
        elif text == 'Your cannon is out of ammo!':
            self.loaded, self.fire_next, self.next_at = False, False, 0
        elif text in ["That isn't your cannon!", 'This is not your cannon.']:
            self.decay()

    def stock(self, target, withdraw):
        missing = [part for part in self.parts_needed() if inventory.count(part) == 0 and bank.count(part) == 0]
        if self.needs_reclaim() or (not self.site and missing and not self.after_claim):
            if inventory.free() < 4:
                yield from bank.deposit_all_matching(lambda name, item_id: True)
            if inventory.free() < 4:
                raise RuntimeError('Need four free slots to reclaim cannon parts.')
            closed = yield from bank.close()
            reached = False
            if closed:
                reached = yield from goto_npc(NULODION, [], self.log)
            if not reached:
                self.failed_claims += 1
                if self.failed_claims >= 3:
                    raise RuntimeError('Could not reach Nulodion for cannon reclaim.')
                return False
            before = [inventory.count(part) for part in PARTS]
            yield from talk_strict(NULODION.npc, ["I've lost my cannon."], self.log)
            if not any([inventory.count(part) > before[index] for index, part in enumerate(PARTS)]):
                self.failed_claims += 1
                if self.failed_claims >= 2:
                    raise RuntimeError('Nulodion did not return any parts. Check cannon ownership and the bank.')
                return False
            self.failed_claims = 0
            self.setup_tile, self.approach_attempts = None, 0
            self.rejected = set()
            self.loaded, self.fire_next, self.after_claim = False, False, True
            self.save(None)
            self.log('Nulodion returned cannon parts. Restocking for the red-dragon field.')
            return False
        if missing:
            raise RuntimeError('Missing cannon supplies: ' + ', '.join(missing))
        for part in self.parts_needed():
            if not inventory.contains(part):
                yield from withdraw(part, 1)
            if not inventory.contains(part):
                raise RuntimeError('Could not pack ' + part)
        if inventory.count(AMMO) < target and bank.count(AMMO):
            yield from withdraw(AMMO, target)
        if not inventory.count(AMMO):
            raise RuntimeError('Out of cannonballs at the bank.')
        self.after_claim = False
        return True

    def choose_tile(self, here):
        reds = npcs.query().name('Red dragon').where(lambda npc: self.anchor.distance_to(npc.network_tile()) <= 22).results()
        occupied = [loc.tile().translate(1, 1) for loc in locs.query().where(lambda loc: loc.id in STAGES).results()]
        best, best_score = None, -100000
        for dx in range(-6, 7, 2):
            for dz in range(-6, 7, 2):
                tile = self.anchor.translate(dx, dz)
                if str(tile) in self.rejected or any([tile.distance_to(center) <= 2 for center in occupied]):
                    continue
                clear = True
                for x in [-1, 0, 1]:
                    if not all([reachability.walkable(tile.translate(x, z)) for z in [-1, 0, 1]]):
                        clear = False
                if not clear:
                    continue
                visible = [dragon for dragon in reds if tile.distance_to(dragon.network_tile()) <= 14 and reachability.line_of_sight(tile, body_origin(dragon.network_tile(), dragon.size), dragon.size)]
                score = len(visible) * 100 - tile.distance_to(here)
                if score > best_score and reachability.can_reach(tile):
                    best, best_score = tile, score
        return best

    def service(self):
        here = game.tile()
        if here is None or self.needs_reclaim():
            return
        if self.setup_blocked and self.site and self.site['stage'] == 0:
            self.setup_blocked = False
            self.decay()
            return
        self.next_at = now_ms() + 1800
        if self.site is None:
            if len(self.rejected) >= 6:
                raise RuntimeError('The red-dragon field refused six cannon placements.')
            center = self.setup_tile or self.choose_tile(here)
            if center is None:
                raise RuntimeError('No clear cannon placement at the red-dragon field.')
            self.setup_tile = center
            if not here.equals(center):
                self.approach_attempts += 1
                if self.approach_attempts > 8:
                    self.rejected.add(str(center))
                    self.setup_tile, self.approach_attempts = None, 0
                else:
                    direct_navigator.walk(center)
                return
            base = inventory.first(PARTS[0])
            if base is None:
                return
            self.save({'x': center.x - 1, 'z': center.z - 1, 'stage': 0, 'world': self.world, 'decayed': False, 'bases_before_setup': inventory.count(PARTS[0])})
            self.absent_since = now_ms()
            base.interact('Set-up')
            self.next_at = now_ms() + 3000
            return
        center = Tile(self.site['x'] + 1, self.site['z'] + 1)
        loc = self.loc_at_site()
        if loc is None or self.pending_base():
            if here.distance_to(center) > 5:
                self.absent_since = 0
                direct_navigator.walk(center)
                return
            if not game.scene_ready():
                return
            if not self.absent_since:
                self.absent_since = now_ms()
            if now_ms() - self.absent_since < 6000:
                return
            if self.pending_base():
                self.rejected.add(str(center))
                self.setup_tile, self.approach_attempts = None, 0
                self.save(None)
            else:
                self.decay()
            return
        self.absent_since = 0
        stage = STAGES.index(loc.id) + 1
        self.stage(stage)
        if here.distance_to(center) > 3:
            direct_navigator.walk(center)
            return
        if stage < 4:
            self.missed_parts += 1
            if self.missed_parts > 6:
                raise RuntimeError('Cannon assembly did not advance.')
            part = inventory.first(PARTS[stage])
            if part:
                part.use_on(loc)
            return
        if self.fire_next:
            sent = loc.interact('Fire')
            self.fire_next = not sent
            self.next_at = now_ms() + (12000 if sent else 1800)
            return
        balls = inventory.first(AMMO)
        before = inventory.count(AMMO)
        if balls and balls.use_on(loc):
            loaded = yield from execution.delay_until(lambda: inventory.count(AMMO) < before, 3000)
            self.loaded = self.loaded or loaded
        self.fire_next = self.loaded
        self.next_at = now_ms() + (600 if self.loaded else 1800)

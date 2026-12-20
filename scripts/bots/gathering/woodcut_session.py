"""GatheringBot's three tick woodcutting session, adapted from rs2b0t 8210032 (MIT)."""

import _core
from rs2004 import execution
from rs2004.bank import bank
from rs2004.catalogs.gathering import is_ent_npc_id
from rs2004.catalogs.tasks import sustain
from rs2004.dialogue import chat_dialog
from rs2004.entities import locs, npcs
from rs2004.game import game, reader, skills
from rs2004.items import inventory
from bots.gathering import woodcut_kit as kit
from bots.gathering.woodcut_cycle import WoodcutCycle


def tree_key(tree):
    tile = tree.tile()
    return (tree.id, tile.x, tile.z, tile.level)


def in_reach(tree):
    here = game.tile()
    if here is None:
        return False
    tile = tree.tile()
    info = reader.loc_type(tree.id)
    width = info.width if info else 1
    length = info.length if info else 1
    if tree.angle % 2:
        width, length = length, width
    dx = max(tile.x - here.x, 0, here.x - tile.x - width + 1)
    dz = max(tile.z - here.z, 0, here.z - tile.z - length + 1)
    return dx + dz == 1 and _core.can_reach_loc(tree.id, tile.x, tile.z)


class WoodcutSession:
    def __init__(self, bot):
        self.bot = bot
        self.cycle = WoodcutCycle()
        self.observation = None
        self.next_carrier_attempt = 0
        self.stopped = False

    def on_tick(self, event):
        if self.stopped:
            return
        now = _core.step_time()
        gap = now - self.observation[1] if self.observation else 600
        me = _core.get_local_player()
        anim = me.animation_id if me is not None else -1
        self.observation = (event.tick, now, gap, anim)
        self.cycle.observe(anim)

    def stop(self):
        self.stopped = True

    def names(self):
        return kit.usable_carrier_names(self.bot.target, skills.level('fletching'))

    def carrier(self):
        pack = inventory.items()
        for name in self.names():
            item = ([candidate for candidate in pack if not candidate.noted and (candidate.name or '').lower() == name.lower()] or [None])[0]
            if item:
                return item
        return None

    def withdraw_carrier(self):
        if self.carrier():
            return
        for name in self.names():
            if bank.count(name) > 0:
                yield from bank.withdraw_x(name, 1)
                return

    def find_tree(self):
        ents = [npc.tile() for npc in npcs.query().results() if is_ent_npc_id(npc.id)]
        candidates = []
        for tree in locs.query().name(self.bot.target).action('Chop down').results():
            tile = tree.tile()
            if self.bot.anchor.distance_to(tile) > self.bot.leash_radius or any([at.distance_to(tile) <= 1 for at in ents]):
                continue
            if tree_key(tree) == self.cycle.key:
                return tree
            candidates.append(tree)
        candidates.sort(key=lambda target: target.distance())
        for tree in candidates:
            if tree.distance() > 4:
                break
            if in_reach(tree):
                return tree
        return candidates[0] if candidates else None

    def batch(self, tree):
        knife = inventory.first('Knife')
        carrier = self.carrier()
        if knife is None or carrier is None or not knife.use_on(carrier):
            return False
        _core.click_button(kit.make_one(carrier.name))
        _core.close_interfaces()
        return tree.interact('Chop down', False)

    def chop(self):
        if bank.is_open():
            yield from bank.close()
            return True
        if chat_dialog.is_open() or reader.modals().main != -1:
            return True
        if self.carrier():
            yield from sustain.run()
            if self.observation is None:
                return True
            tick, at, gap, anim = self.observation
            tree = self.find_tree()
            action = self.cycle.step(tick, at, gap, _core.step_time() - at,
                                      tree_key(tree) if tree else None, tree is not None and in_reach(tree),
                                      anim, skills.xp('woodcutting'))
            if tree is None:
                here = game.tile()
                if here and self.bot.anchor.distance_to(here) > self.bot.leash_radius:
                    yield from self.bot.walk_home_if_needed()
            elif action == 'chop':
                tree.interact('Chop down')
            elif action == 'batch' and self.batch(tree):
                self.cycle.dispatched(tick, _core.step_time(), skills.xp('woodcutting'))
                self.bot.set_status('3-tick chopping')
            return True
        if self.names()[0] == 'Logs' and self.bot.target != 'Tree' and game.tick() >= self.next_carrier_attempt:
            self.next_carrier_attempt = game.tick() + 30
            tree = locs.query().name('Tree', 'Dead tree').action('Chop down').within(40).nearest()
            if tree and tree.interact('Chop down'):
                yield from execution.delay_until_ticks(lambda: inventory.contains('Logs'), 20)
                return True
        return False

    def stall_details(self):
        return str({'observation': self.observation, 'carrier': self.carrier().name if self.carrier() else None,
                    'batches': self.cycle.batches, 'misses': self.cycle.misses, 'resyncs': self.cycle.resyncs,
                    'ticks_without_xp': self.cycle.seen - self.cycle.last_gain})

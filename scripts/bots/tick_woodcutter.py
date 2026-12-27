"""Standalone TickWoodcutter from rs2b0t a34b2a1c (MIT, see thirdparty/rs2b0t)."""

import _core
from rs2004.catalogs import WOODCUTTING_LOCATION_OPTIONS, resolve_woodcutting_location
from rs2004.catalogs.gathering import is_ent_npc_id
from rs2004.catalogs.tool_acquire import TOOL_ACQUIRE_OPTIONS, parse_tool_acquire_mode
from rs2004.traversal import nearest_bank, approach_of
from bots.gathering import woodcut_kit as kit
from bots.gathering.woodcut_cycle import WoodcutCycle

SETTINGS = {
    'tree_name': SettingDef('string', 'Willow', 'Tree name', options=['Tree', 'Oak', 'Willow', 'Maple tree', 'Yew', 'Magic tree']),
    'location': SettingDef('string', 'Seers Willows', 'Location', options=WOODCUTTING_LOCATION_OPTIONS),
    'radius': SettingDef('number', 24, 'Radius (tiles)', min=2, max=64),
    'custom_location': SettingDef('tile', Tile(3200, 3200, 0), 'Custom position',
                                  show_if={'key': 'location', 'any_of': ['Use Custom Position']}),
    'bank': SettingDef('boolean', False, 'Bank haul', help='Bank full loads instead of dropping extra logs.'),
    'tool_acquire': SettingDef('string', 'Off', 'Acquire tools', options=TOOL_ACQUIRE_OPTIONS,
                               help='Buy or repair a missing axe at Bob.'),
    'diagnostics': SettingDef('boolean', True, 'Timing diagnostics'),
}


def travel_plan(location, start, custom):
    camp = resolve_woodcutting_location(location, start)
    if camp is not None:
        return camp.spot, camp.bank_stand
    anchor = custom if location.lower() == 'use custom position' else start
    nearby = nearest_bank(anchor)
    return anchor, approach_of(nearby) if nearby else None


def tree_key(tree):
    tile = tree.tile()
    return (tree.id, tile.x, tile.z, tile.level)


def in_reach(tree):
    here = game.tile()
    tile = tree.tile()
    info = reader.loc_type(tree.id)
    width = info.width if info else 1
    length = info.length if info else 1
    if tree.angle % 2:
        width, length = length, width
    dx = max(tile.x - here.x, 0, here.x - tile.x - width + 1)
    dz = max(tile.z - here.z, 0, here.z - tile.z - length + 1)
    return dx + dz == 1 and _core.can_reach_loc(tree.id, tile.x, tile.z)


class TickWoodcutter(LoopingBot):
    # The cycle gates actions by observed tick; a tick wait after the generator finishes can miss the next tick.
    loop_cadence = {'kind': 'frame'}

    def __init__(self):
        self.cycle = WoodcutCycle()
        self.observation = None
        self.status = 'Starting'

    def on_start(self):
        yield from execution.delay_until(lambda: game.ingame() and game.tile() is not None, 0)
        self.tree_name = self.settings.str('tree_name', 'Willow')
        self.location = self.settings.str('location', 'Seers Willows')
        self.anchor, self.stand = travel_plan(self.location, game.tile(), self.settings.tile('custom_location', game.tile()))
        self.radius = self.settings.num('radius', 24)
        self.bank_mode = self.settings.bool('bank', False)
        self.acquire = parse_tool_acquire_mode(self.settings.str('tool_acquire', 'Off')) == 'on'
        self.diagnostics = self.settings.bool('diagnostics', True)
        self.preferred = kit.carrier_name(self.tree_name, skills.level('fletching'))
        self.active = self.preferred
        self.start_xp = skills.xp('woodcutting')
        self.started = _core.step_time()
        self.log(f'{self.tree_name} at {self.anchor}, preferred carrier {self.preferred}')

    def on_tick(self, e):
        now = _core.step_time()
        gap = now - self.observation[1] if self.observation else 600
        me = _core.get_local_player()
        anim = me.animation_id if me is not None else -1
        self.observation = (e.tick, now, gap, anim)
        self.cycle.observe(anim)

    def held_count(self, name):
        return inventory.count(name)

    def return_to_camp(self):
        self.status = 'Returning to camp'
        yield from traversal.walk_resilient(self.anchor, radius=min(3, self.radius), attempts=2, timeout_ms=90000, log=self.log)

    def find_tree(self):
        ents = [n.tile() for n in npcs.query().results() if is_ent_npc_id(n.id)]
        candidates = []
        for tree in locs.query().name(self.tree_name).action('Chop down').results():
            tile = tree.tile()
            if self.anchor.distance_to(tile) > self.radius or any([t.distance_to(tile) <= 1 for t in ents]):
                continue
            if tree_key(tree) == self.cycle.key:
                return tree
            candidates.append(tree)
        candidates.sort(key=lambda t: t.distance())
        for tree in candidates:
            if tree.distance() > 4:
                break
            if in_reach(tree):
                return tree
        return candidates[0] if candidates else None

    def batch(self, tree, carrier):
        knife = inventory.first('Knife')
        if knife is None:
            return False
        if not self.bank_mode:
            kit.drop_extra(carrier, 1)
        # Queue all four actions in one client step, with no intervening walk or wait.
        if not knife.use_on(carrier):
            return False
        _core.click_button(kit.make_one(carrier.name))
        _core.close_interfaces()
        return tree.interact('Chop down', False)

    def loop(self):
        if not game.ingame() or not game.scene_ready() or self.observation is None:
            return
        if bank.is_open():
            yield from bank.close()
            return
        if chat_dialog.can_continue():
            yield from chat_dialog.continue_()
            return
        if chat_dialog.is_open() or reader.modals().main != -1:
            return
        if self.bank_mode and inventory.is_full():
            if self.stand is None:
                self.request_finish('No bank available')
                return
            self.status = 'Banking'
            yield from kit.restock(self)
            return
        carrier = kit.carrier(self.active)
        if carrier is None or not kit.has_axe() or not inventory.contains('Knife'):
            self.status = 'Provisioning'
            self.preferred = kit.carrier_name(self.tree_name, skills.level('fletching'))
            yield from kit.provision(self)
            return
        self.active = carrier.name
        if inventory.is_full():
            if self.bank_mode:
                if self.stand is None:
                    self.request_finish('No bank available')
                    return
                self.status = 'Banking'
                yield from kit.restock(self)
            else:
                self.status = 'Dropping logs'
                if not kit.drop_extra(carrier, 5):
                    self.request_finish('Full backpack with no spare logs to drop')
            return
        if game.tile().distance_to(self.anchor) > self.radius:
            yield from self.return_to_camp()
            return

        tick, at, gap, anim = self.observation
        tree = self.find_tree()
        key = tree_key(tree) if tree else None
        xp = skills.xp('woodcutting')
        misses = self.cycle.misses
        action = self.cycle.step(tick, at, gap, _core.step_time() - at, key, tree is not None and in_reach(tree), anim, xp)
        if self.diagnostics and self.cycle.misses > misses:
            self.log(f'Timing recovery until tick {self.cycle.recovery}')
        if tree is None:
            self.status = 'Waiting for trees'
        elif action == 'chop':
            self.status = 'Chopping'
            tree.interact('Chop down')
        elif action == 'batch' and self.batch(tree, carrier):
            self.cycle.dispatched(tick, _core.step_time(), xp)
            self.status = '3-tick chopping'
            if self.diagnostics:
                self.log(f'Batch @{tick}, gaps {self.cycle.gaps}, XP gained {xp - self.start_xp}')

    def on_progress_report(self):
        gained = skills.xp('woodcutting') - self.start_xp
        elapsed = max(1, _core.step_time() - self.started)
        return {'Status': self.status, 'Tree': self.tree_name, 'Location': self.location, 'Carrier': self.active,
                'Mode': 'Bank' if self.bank_mode else 'Drop', 'XP': gained, 'XP/hr': int(gained * 3600000 / elapsed),
                'Batches': self.cycle.batches, 'Misses': self.cycle.misses, 'Gaps': str(self.cycle.gaps),
                'Fletch ticks': self.cycle.fletches, 'Tool acquisition': self.acquire}


BOT = define_bot(
    name='TickWoodcutter',
    create=TickWoodcutter,
    description='Three-tick woodcutting with a knife and carrier log. Bank or drop the haul.',
    category='Woodcutting',
    tags=['gathering', 'banking', 'drop'],
    settings_schema=SETTINGS,
)

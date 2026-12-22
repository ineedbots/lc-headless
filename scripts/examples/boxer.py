import random
from rs2004.catalogs import ContinueDialog

SETTINGS = {
    'start_location': SettingDef('tile', [2654, 3300, 0], label='Start location'),
    'pray_location': SettingDef('tile', [2617, 3307, 0], label='Pray location'),
    'npc_sid': SettingDef('number', 3553, 'NPC ServerID', -1, 65536, help='NPC SID'),
    'radius': SettingDef('number', 1, min=0, label='Fight and loot radius (tiles)'),
    'combat_style': SettingDef('string', 'strength', label='Combat style', options=COMBAT_STYLE_OPTIONS),
}
POLL_TICKS = 1
PFM = 'Protect from melee'

class Boxer(TaskBot):
    def on_reconnect(self):
        self.pid_reroll_timer = game.tick()
        self.restore_flicking()
        self.restore_attacking()

    def on_start(self):
        self.pre_attack_id = self.settings.npc_sid

        self.last_flick_tick = 0
        self.allow_flicking = True

        self.pre_attack_npc = None

        self.on_reconnect()

        self.pray_requested = False
        self.command('pray', self.request_pray, 'Go to the altar and recharge prayer')

        self.add(
            ContinueDialog(),
            Task(lambda: not game.has_combat_style(self.settings.combat_style), self.set_style, label='style'),
            Task(lambda: self.pray_requested or not prayer.available(PFM), self.go_pray, label='pray'),
            Task(lambda: True, self.go_to_npc, label='default'),
        )

    def request_pray(self, command):
        self.pray_requested = True
        log('Prayer trip requested')

    def ensure_reachable(self, tile, force=False):
        if not force and direct_navigator.reachable(tile):
            return True

        yield from traversal.walk_resilient(
            tile, radius=1, timeout_ms=120000,
            use_teleport_catalog=False, log=lambda msg: log(msg))

        return direct_navigator.reachable(tile)

    def go_pray(self):
        log('going to go pray')
        self.pray_requested = False
        self.kill_attacking()
        self.kill_flicking()

        reachable = yield from self.ensure_reachable(self.settings.pray_location, True)
        if not reachable:
            log('couldnt reach pray location')
            self.restore_attacking()
            self.restore_flicking()
            yield from execution.delay_ticks(POLL_TICKS)
            return

        altar = yield from find_scene_target(lambda: locs.query().action('Pray-at').nearest())
        if not altar:
            log('couldnt find pray obj')
            self.restore_attacking()
            self.restore_flicking()
            yield from execution.delay_ticks(POLL_TICKS)
            return

        before = skills.effective('prayer')
        if not (altar.interact('Pray-at')):
            log('couldnt interact pray obj')
            self.restore_attacking()
            self.restore_flicking()
            yield from execution.delay_ticks(POLL_TICKS)
            return

        yield from execution.delay_until(lambda: skills.effective('prayer') > before, 6000)
        log('prayed')

        self.restore_attacking()
        self.restore_flicking()

    def kill_attacking(self):
        self.pre_attack_id = None

    def restore_attacking(self):
        self.pre_attack_id = self.settings.npc_sid

    def kill_flicking(self):
        self.allow_flicking = False
        if prayer.active(PFM):
            prayer.toggle(PFM, False)

    def restore_flicking(self):
        self.allow_flicking = True

    def set_style(self):
        game.set_combat_style(self.settings.combat_style)
        yield from execution.delay_until(lambda: game.has_combat_style(self.settings.combat_style), 3000)

    def go_to_npc(self):
        # make sure we can reach the npc
        npc = None
        if self.pre_attack_id is not None:
            npc = npcs.get(int(self.pre_attack_id))
            if npc is not None:
                reachable = yield from self.ensure_reachable(npc.tile())
                if not reachable:
                    log('couldnt go to npc')
                    yield from execution.delay_ticks(POLL_TICKS)
                    return

        # go to respawn point
        if npc is None:
            self.kill_flicking()
            here = game.tile()
            if here is None:
                log('uh')
                yield from execution.delay_ticks(POLL_TICKS)
                return

            start = self.settings.start_location
            if here.level != start.level or here.distance_to(start) > self.settings.radius:
                log('going to spawn location')
                reachable = yield from self.ensure_reachable(start, True)
                if not reachable:
                    log('couldnt go to spawn location')
                    yield from execution.delay_ticks(POLL_TICKS)
                    return
        else:
            self.restore_flicking()

            if game.in_combat() or npc.targets_me():
                self.pid_reroll_timer = game.tick()
            elif npc.target is not None and npc.target[0] == 'player':
                if npc.target[1] != players.local().index:
                    log(abs(game.tick() - self.pid_reroll_timer), 'ticks; our pid:', players.local().index, '; attacker:', players.query().where(lambda player: player.index == npc.target[1]).first())

                if abs(game.tick() - self.pid_reroll_timer) > (100 * 5) and npc.target[1] < players.local().index and False: # pid process order isn't true
                    self.kill_flicking()

                    secs = random.randint(1, 15)
                    log('relogging due to lower pid out killing us, will log in in', secs, 'secs')
                    relog(secs)

                    yield from execution.delay_ticks(POLL_TICKS)
                    return

        yield from execution.delay_ticks(POLL_TICKS)

    def on_tick(self, e):
        now_tick = e.tick
        if self.allow_flicking and abs(now_tick - self.last_flick_tick) >= 3:
            self.last_flick_tick = now_tick

            if prayer.available(PFM):
                if not prayer.active(PFM):
                    prayer.toggle(PFM, True)
                else:
                    prayer.toggle(PFM, False) # toggle checks if its active or not, this tick it is active
                    prayer.toggle(PFM, False) # so setting it False twice will turn it off and back on

        if self.pre_attack_id is not None:
            npc = npcs.get(int(self.pre_attack_id))
            if npc is not None:
                npc.interact('Attack')
                self.pre_attack_npc = npc
            elif self.pre_attack_npc is not None:
                self.pre_attack_npc.interact('Attack', False) # pre attack doesn't work anyway


    def on_kill_signal(self):
        self.kill_flicking()
        stop_account()


BOT = define_bot(
    name='Boxer',
    create=Boxer,
    description='Boxes',
    category='Combat',
    settings_schema=SETTINGS,
)

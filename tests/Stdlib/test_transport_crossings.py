"""Transport handlers over simulated scene and dialogue updates; no handler methods are replaced."""

import json
import rs2004.traversal as walker
import rs2004.routeplan as routes
from rs2004 import execution
from rs2004.walkgeom import PathTile


class Message:
    def __init__(self, text):
        self.text = text


class Entity:
    def __init__(self, world, name, actions, tile=None, id=123):
        self.world = world
        self.name = name
        self.ops = actions
        self.position = tile or Tile(3200, 3200)
        self.id = id
        self.layer = LAYER_WALL
        self.on_interact = None

    def tile(self):
        return self.position

    def distance(self):
        return self.position.distance_to(self.world.here)

    def actions(self):
        return self.ops

    def interact(self, action):
        self.world.interactions.append((self.name, action))
        if action not in self.ops:
            return False
        return self.on_interact(action) if self.on_interact is not None else True


class Query:
    def __init__(self, entities, world):
        self.entities = list(entities)
        self.world = world

    def name(self, names):
        names = names if isinstance(names, list) else [names]
        wanted = [name.lower() for name in names]
        return self.where(lambda entity: (entity.name or '').lower() in wanted)

    def action(self, action):
        return self.where(lambda entity: action.lower() in [op.lower() for op in entity.actions()])

    def where(self, predicate):
        self.entities = [entity for entity in self.entities if predicate(entity)]
        return self

    def within_of(self, tile, radius):
        return self.where(lambda entity: entity.tile().distance_to(tile) <= radius)

    def within(self, radius):
        return self.within_of(self.world.here, radius)

    def nearest(self):
        self.entities.sort(key=lambda entity: entity.distance())
        return self.entities[0] if self.entities else None


class Entities:
    def __init__(self, world, field):
        self.world = world
        self.field = field

    def query(self):
        return Query(getattr(self.world, self.field), self.world)


class Dialogue:
    def __init__(self, world):
        self.world = world
        self.open = False
        self.choices = []
        self.lines = []
        self.chosen = []
        self.continued = 0
        self.on_choose = None

    def is_open(self):
        return self.open

    def options(self):
        return self.choices

    def texts(self):
        return self.lines

    def can_continue(self):
        return self.open and not self.choices

    def continue_(self):
        self.continued += 1
        self.open = False
        yield execution.Ticks(1)

    def choose_option(self, choice):
        assert choice in self.choices
        self.chosen.append(choice)
        self.open = False
        self.choices = []
        if self.on_choose is not None:
            self.on_choose(choice)
        yield execution.Ticks(1)


class NoModals:
    def is_open(self):
        return False


class TransportWorld:
    def __init__(self):
        self.here = Tile(3200, 3200)
        self.now = 0
        self.ticks = 0
        self.events = []
        self.on_advance = None
        self.loc_items = []
        self.npc_items = []
        self.held = []
        self.coins = 30
        self.quest_statuses = {}
        self.skill_levels = {}
        self.interactions = []
        self.walks = []
        self.spells = []
        self.waits = []
        self.logs = []
        self.messages = []
        self.passable = False
        self.walk_ack = True
        self.spell_ack = True
        self.spell_landing = None
        self.crossings = []
        self.teleports = []
        self.route = []
        self.requests = []
        self.dialogue = Dialogue(self)

    def __enter__(self):
        self.saved = []
        for owner, name, value in [
            (walker, '_core', self), (execution, '_core', self),
            (walker, 'local_tile', lambda: self.here), (walker, 'game', self),
            (walker, 'game_messages', self), (walker, 'inventory', self),
            (walker, 'quests', self), (walker, 'skills', self),
            (walker, 'locs', Entities(self, 'loc_items')), (walker, 'npcs', Entities(self, 'npc_items')),
            (walker, 'chat_dialog', self.dialogue), (walker, 'modals', NoModals()),
            (walker, 'world_state', lambda: {'items': {}, 'worn': {}, 'quests': {}}),
            (walker, 'bank_locations', lambda: []), (walker, 'gate_item_candidates', lambda: {}),
            (routes, '_crossings', self.crossings), (routes, '_teleports', self.teleports),
        ]:
            self.saved.append((owner, name, getattr(owner, name)))
            setattr(owner, name, value)
        self.essence_before = routes.essence_session.get_return_id()
        return self

    def __exit__(self, *args):
        self.saved.reverse()
        for owner, name, value in self.saved:
            setattr(owner, name, value)
        routes.essence_session.note_entry(self.essence_before)

    def step_time(self):
        return self.now

    def tick(self):
        return self.ticks

    def points(self):
        return getattr(self, 'quest_points', 0)

    def get_level(self):
        return self.here.level

    def can_step(self, x, z, to_x, to_z):
        return self.passable

    def can_reach_entity(self, x, z):
        return self.passable

    def combat_level(self):
        return 50

    def in_combat(self):
        return False

    def in_scene(self, x, z):
        return True

    def is_reachable(self, x, z):
        return self.passable

    def local_reach(self, text):
        request = json.loads(text)
        return json.dumps([row[2] == self.here.level and self.is_reachable(row[0], row[1]) for row in request['targets']])

    def walk_tile(self, x, z, level):
        return [1 if self.passable else 0, 0]

    def find_world_path(self, text):
        self.requests.append(json.loads(text))
        return json.dumps({'ok': True, 'cost': 1, 'expanded': 2, 'waypoints': self.route})

    def walk_to(self, x, z, run):
        self.walks.append((x, z, run))
        if self.walk_ack:
            tile = Tile(x, z, self.here.level)
            self.events.append(('land', tile))
        return self.walk_ack

    def teleport(self, name):
        self.spells.append(name)
        if self.spell_ack and self.spell_landing is not None:
            self.events.append(('land', self.spell_landing))
        return self.spell_ack

    def land(self, tile):
        self.here = tile

    def climb(self, action):
        self.events.append(('land', Tile(3200, 3200, 1)))
        return True

    def sail(self, action):
        self.events.append(('land', Tile(3000, 3000, 1)))
        return True

    def mark(self):
        return len(self.messages)

    def since(self, mark):
        return [Message(text) for text in self.messages[mark:]]

    def saw_since(self, mark, text):
        return any([text.lower() in message.lower() for message in self.messages[mark:]])

    def first_since(self, mark, text):
        for message in self.messages[mark:]:
            if text.lower() in message.lower():
                return Message(message)
        return None

    def count(self, name):
        return self.coins if name == 'Coins' else 0

    def items(self):
        return self.held

    def status(self, name):
        return self.quest_statuses.get(name, 'not_started')

    def level(self, skill):
        return self.skill_levels.get(skill, 1)

    def run(self, task):
        for guard in range(120):
            try:
                wait = next(task)
            except StopIteration as stopped:
                return stopped.value
            self.waits.append(wait)
            assert isinstance(wait, execution.Update) or isinstance(wait, execution.Ticks)
            elapsed = 600 * wait.count if isinstance(wait, execution.Ticks) else 500
            self.now += elapsed
            self.ticks += wait.count if isinstance(wait, execution.Ticks) else 1
            events = self.events
            self.events = []
            for kind, value in events:
                if kind == 'land':
                    self.here = value
                elif kind == 'message':
                    self.messages.append(value)
                elif kind == 'open':
                    value.ops = ['Close']
                    self.passable = True
                elif kind == 'actions':
                    entity, actions = value
                    entity.ops = actions
                elif kind == 'dialogue':
                    self.dialogue.open = True
                    self.dialogue.choices, self.dialogue.lines = value
                else:
                    assert False, 'unknown simulated update'
            if self.on_advance is not None:
                self.on_advance()
        assert False, 'transport exceeded the simulated update budget'

    def take(self, transport, landing=None):
        landing = landing or Tile(3201, 3200)
        self.hop = PathTile(landing.x, landing.z, landing.level, transport)
        self.walk = walker._Traversal()
        return self.run(self.walk._take_hop(Tile(3200, 3200), self.hop, self.logs.append))


def door():
    return {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3200, 'loc_z': 3200}


def test_broken_fence_accepts_the_289_landing_without_climbing_back_out():
    for start_z, end_z, waypoint_z in [(3491, 3493, 3494), (3494, 3492, 3492)]:
        with TransportWorld() as world:
            world.here = Tile(3306, start_z)
            fence = Entity(world, 'Broken fence', ['Climb-over'], Tile(3305, 3493), id=2618)
            world.loc_items = [fence]

            def cross(action):
                world.events.append(('land', Tile(3305, end_z)))
                return True

            fence.on_interact = cross
            transport = {'kind': 'shortcut', 'loc_name': 'Broken fence', 'action': 'Climb-over',
                         'loc_x': 3305, 'loc_z': 3493, 'loc_id': 2618, 'to_tile': [3305, end_z]}
            hop = PathTile(3305, waypoint_z, 0, transport)
            walk = walker._Traversal()
            assert world.run(walk._take_hop(Tile(3305, start_z), hop, world.logs.append)) == 'crossed'
            assert world.here == Tile(3305, end_z)
            assert world.interactions == [('Broken fence', 'Climb-over')]
            assert walk._avoid_doors == []


def ladder():
    return {'kind': 'loc', 'loc_name': 'Ladder', 'action': 'Climb-down', 'loc_id': 1759,
            'loc_x': 3200, 'loc_z': 3200, 'to_level': 1}


def test_brimhaven_entry_waits_for_payment_and_accepts_an_existing_payment():
    for mode in ['pay', 'already-paid', 'refused', 'silent', 'missing-npc', 'missing-door', 'no-arrival']:
        with TransportWorld() as world:
            world.here = Tile(2747, 3152)
            world.coins = 1200
            approach = Tile(2747, 3152)
            transport = {'kind': 'dungeon', 'loc_id': 5083, 'loc_x': 2743, 'loc_z': 3153,
                         'loc_name': 'Dungeon entrance', 'action': 'Enter', 'to_tile': [2713, 9564]}
            hop = PathTile(2713, 9564, 0, transport)
            npc = Entity(world, 'Saniboch', ['Pay'], Tile(2747, 3152))
            door = Entity(world, 'Dungeon entrance', ['Enter'], Tile(2743, 3153), id=5083)

            def pay(action):
                if mode == 'refused':
                    return False
                if mode == 'pay' or mode == 'missing-door' or mode == 'no-arrival':
                    world.coins -= 875
                if mode == 'already-paid':
                    world.dialogue.lines = ['You have already given me lots of nice coins.']
                    world.dialogue.open = True
                return True

            def enter(action):
                if mode != 'no-arrival':
                    world.events.append(('land', Tile(2713, 9564)))
                return True

            npc.on_interact = pay
            door.on_interact = enter
            world.npc_items = [] if mode == 'missing-npc' else [npc]
            world.loc_items = [] if mode == 'missing-door' else [door]
            assert world.run(walker._Traversal()._handle_transport(approach, hop, world.logs.append)) == (mode in ['pay', 'already-paid'])
            if mode in ['silent', 'refused', 'missing-npc']:
                assert ('Dungeon entrance', 'Enter') not in world.interactions


def test_kalphite_entry_installs_rope_before_climbing_and_accepts_open_entrance():
    for mode in ['closed', 'open', 'no-rope', 'rope-refused', 'silent', 'no-arrival']:
        with TransportWorld() as world:
            world.here = Tile(3226, 3108)
            approach = Tile(3226, 3108)
            transport = {'kind': 'dungeon', 'loc_id': 3827, 'open_loc_id': 3828, 'loc_x': 3227, 'loc_z': 3108,
                         'loc_name': 'Tunnel entrance', 'action': 'Climb-down', 'to_tile': [3483, 9510], 'to_level': 2}
            hop = PathTile(3483, 9510, 2, transport)
            entrance = Entity(world, 'Tunnel entrance', ['Climb-down'] if mode == 'open' else [], Tile(3227, 3108), id=3828 if mode == 'open' else 3827)
            rope = Entity(world, 'Rope', [])

            def install(loc):
                if mode == 'rope-refused':
                    return False
                if mode != 'silent':
                    entrance.id = 3828
                    entrance.ops = ['Climb-down']
                return True

            def climb(action):
                if mode != 'no-arrival':
                    world.events.append(('land', Tile(3483, 9510, 2)))
                return True

            rope.use_on = install
            world.first = lambda name: None if mode == 'no-rope' else rope
            entrance.on_interact = climb
            world.loc_items = [entrance]
            assert world.run(walker._Traversal()._handle_transport(approach, hop, world.logs.append)) == (mode in ['closed', 'open'])
            if mode in ['no-rope', 'rope-refused', 'silent']:
                assert world.interactions == []


def ship():
    return {'kind': 'npc', 'loc_name': 'Captain', 'action': 'Pay-fare', 'loc_x': 3200, 'loc_z': 3200,
            'to_tile': [3000, 3000]}


def spell():
    return {'kind': 'teleport', 'family': 'spell', 'loc_name': 'Falador teleport',
            'teleport_id': 'falador', 'to_tile': [3000, 3000]}


def add_ship(world):
    world.crossings.append({'x': 3200, 'z': 3200, 'level': 0, 'locName': 'Captain', 'npc': 'Captain',
                            'action': 'Pay-fare', 'requires': {'item': 'Coins', 'count': 30},
                            'dialogue': {'choose': ['Yes please']},
                            'toTile': {'x': 3000, 'z': 3000, 'level': 1}, 'label': 'Test ferry'})
    captain = Entity(world, 'Captain', ['Pay-fare', 'Talk-to'])
    world.npc_items.append(captain)
    return captain


def add_glory(world):
    world.teleports.append({'teleportId': 'glory', 'family': 'jewellery', 'to': {'level': 0},
                            'itemNameMatch': ['amulet of glory'], 'dialogueChoose': ['Edgeville']})
    item = Entity(world, 'Amulet of glory(4)', ['Wear', 'Rub'])
    world.held = [item]
    return item


def glory():
    return {'kind': 'teleport', 'family': 'jewellery', 'loc_name': 'Rub glory',
            'teleport_id': 'glory', 'to_tile': [3000, 3000]}


def test_a_closed_door_opens_then_waits_a_tick_before_walking_through():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        world.loc_items = [loc]

        def opened(action):
            world.events.append(('open', loc))
            return True

        loc.on_interact = opened
        assert world.take(door()) == 'crossed'
        assert world.here == Tile(3201, 3200)
        assert world.interactions == [('Door', 'Open')]
        assert world.walks == [(3201, 3200, False)]
        assert isinstance(world.waits[1], execution.Ticks) and world.waits[1].count == 1
        assert world.hop.transport is None


def test_walk_to_executes_a_door_hop_from_the_planners_waypoints():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        world.loc_items = [loc]
        world.route = [{'x': 3200, 'z': 3200, 'level': 0},
                       {'x': 3201, 'z': 3200, 'level': 0, 'transport': door()}]

        def opened(action):
            world.events.append(('open', loc))
            return True

        loc.on_interact = opened
        walk = walker._Traversal()
        assert world.run(walk.walk_to(Tile(3201, 3200), radius=0, timeout_ms=10000))
        assert walk.last_outcome == 'arrived'
        assert len(world.requests) == 1
        assert world.interactions == [('Door', 'Open')]
        assert world.walks == [(3201, 3200, False)]


def test_a_door_interaction_refusal_does_not_walk_through_it():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        loc.on_interact = lambda action: False
        world.loc_items = [loc]
        assert world.take(door()) == 'repath'
        assert world.walks == [] and world.waits == []
        assert world.walk._door_strikes == {'3200,3200': 1}


def test_a_door_cant_reach_reply_stops_the_crossing_without_a_walk_click():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        world.loc_items = [loc]

        def unreachable(action):
            world.events.append(('message', "I can't reach that!"))
            return True

        loc.on_interact = unreachable
        assert world.take(door()) == 'repath'
        assert world.walks == []
        assert len(world.interactions) == 1


def test_a_quest_locked_door_is_blacklisted_and_its_dialogue_dismissed():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        world.loc_items = [loc]

        def locked(action):
            world.events.append(('dialogue', ([], ['You need a key to open this door.'])))
            return True

        loc.on_interact = locked
        assert world.take(door()) == 'repath'
        assert world.walk._avoid_doors == [[3200, 3200]]
        assert world.dialogue.continued == 1
        assert not world.dialogue.open
        assert world.walks == []


def test_a_quest_lock_in_game_chat_also_blacklists_the_door():
    with TransportWorld() as world:
        loc = Entity(world, 'Door', ['Open'])
        world.loc_items = [loc]

        def locked(action):
            world.events.append(('message', 'You need a key to open this door.'))
            return True

        loc.on_interact = locked
        assert world.take(door()) == 'repath'
        assert world.walk._avoid_doors == [[3200, 3200]]
        assert world.dialogue.continued == 0
        assert world.walks == []


def test_a_ladder_uses_its_exact_placement_and_waits_for_the_new_level():
    with TransportWorld() as world:
        neighbour = Entity(world, 'Ladder', ['Climb-down'], Tile(3201, 3200), id=1759)
        target = Entity(world, 'Ladder', ['Climb-down'], id=1759)
        world.loc_items = [neighbour, target]

        target.on_interact = world.climb
        assert world.take(ladder(), Tile(3200, 3200, 1)) == 'crossed'
        assert world.here.level == 1
        assert len(world.interactions) == 1
        assert world.waits[-1].count == 2


def test_a_missing_ladder_does_not_use_the_neighbouring_placement():
    with TransportWorld() as world:
        world.loc_items = [Entity(world, 'Ladder', ['Climb-down'], Tile(3201, 3200), id=1759)]
        assert world.take(ladder(), Tile(3200, 3200, 1)) == 'repath'
        assert world.interactions == []
        assert world.now >= walker.SCENE_REBUILD_MS


def test_a_ladder_can_appear_during_a_scene_rebuild():
    with TransportWorld() as world:
        def rebuilt():
            if world.now >= 1000:
                target = Entity(world, 'Ladder', ['Climb-down'], id=1759)
                target.on_interact = world.climb
                world.loc_items = [target]
                world.on_advance = None

        world.on_advance = rebuilt
        assert world.take(ladder(), Tile(3200, 3200, 1)) == 'crossed'
        assert world.interactions == [('Ladder', 'Climb-down')]


def test_a_shut_trapdoor_is_opened_before_using_its_climb_action():
    with TransportWorld() as world:
        target = Entity(world, 'Trapdoor', ['Open'], id=1759)
        world.loc_items = [target]

        def interact(action):
            if action == 'Open':
                world.events.append(('actions', (target, ['Climb-down'])))
                return True
            return world.climb(action)

        target.on_interact = interact
        transport = ladder()
        transport['loc_name'] = 'Trapdoor'
        assert world.take(transport, Tile(3200, 3200, 1)) == 'crossed'
        assert world.interactions == [('Trapdoor', 'Open'), ('Trapdoor', 'Climb-down')]
        assert world.here.level == 1


def test_a_ladder_cant_reach_reply_steps_to_the_approach_then_retries_once():
    with TransportWorld() as world:
        world.here = Tile(3199, 3200)
        target = Entity(world, 'Ladder', ['Climb-down'], id=1759)
        world.loc_items = [target]

        def climbed(action):
            if len(world.interactions) == 1:
                world.events.append(('message', "I can't reach that!"))
            else:
                world.events.append(('land', Tile(3200, 3200, 1)))
            return True

        target.on_interact = climbed
        assert world.take(ladder(), Tile(3200, 3200, 1)) == 'crossed'
        assert world.walks == [(3200, 3200, False)]
        assert world.interactions == [('Ladder', 'Climb-down'), ('Ladder', 'Climb-down')]
        assert world.walk._door_strikes == {}


def test_landing_on_the_wrong_level_does_not_complete_a_ladder_hop():
    with TransportWorld() as world:
        target = Entity(world, 'Ladder', ['Climb-down'], id=1759)
        world.loc_items = [target]

        def wrong_level(action):
            world.events.append(('land', Tile(3200, 3200, 2)))
            return True

        target.on_interact = wrong_level
        assert world.take(ladder(), Tile(3200, 3200, 1)) == 'repath'
        assert len(world.interactions) == 2
        assert world.hop.transport is not None


def test_a_spell_teleport_waits_for_landing_and_scene_settling():
    with TransportWorld() as world:
        world.teleports.append({'teleportId': 'falador', 'family': 'spell', 'to': {'level': 0}})
        world.spell_landing = Tile(3000, 3000)
        assert world.take(spell(), Tile(3000, 3000)) == 'crossed'
        assert world.spells == ['Falador teleport']
        assert world.hop.transport is None
        assert world.waits[-1].count == 2


def test_a_spell_that_cannot_be_cast_is_suppressed_without_blacking_out_doors():
    with TransportWorld() as world:
        world.spell_ack = False
        assert world.take(spell(), Tile(3000, 3000)) == 'repath'
        assert world.walk._suppressed_teleports == ['falador']
        assert world.walk._door_strikes == {}
        assert world.waits == []


def test_a_spell_that_never_lands_times_out_and_requests_another_route():
    with TransportWorld() as world:
        assert world.take(spell(), Tile(3000, 3000)) == 'repath'
        assert world.now >= walker.TELEPORT_LAND_MS
        assert world.walk._suppressed_teleports == ['falador']


def test_an_unexpected_teleport_landing_replans_without_suppressing_a_working_teleport():
    with TransportWorld() as world:
        transport = spell()
        transport['accept_any_landing'] = True
        world.spell_landing = Tile(3100, 3100)
        assert world.take(transport, Tile(3000, 3000)) == 'repath'
        assert world.walk._suppressed_teleports == []
        assert world.hop.transport is None
        assert any(['not where planned' in line for line in world.logs])


def test_jewellery_is_rubbed_and_its_named_destination_chosen_before_landing():
    with TransportWorld() as world:
        item = add_glory(world)

        def rub(action):
            world.events.append(('dialogue', (['Karamja', 'Edgeville'], [])))
            return True

        item.on_interact = rub
        world.dialogue.on_choose = lambda choice: world.events.append(('land', Tile(3000, 3000)))
        assert world.take(glory(), Tile(3000, 3000)) == 'crossed'
        assert world.interactions == [('Amulet of glory(4)', 'Rub')]
        assert world.dialogue.chosen == ['Edgeville']
        assert world.spells == []


def test_jewellery_without_the_catalogued_destination_is_not_chosen_at_random():
    with TransportWorld() as world:
        item = add_glory(world)

        def rub(action):
            world.events.append(('dialogue', (['Karamja'], [])))
            return True

        item.on_interact = rub
        assert world.take(glory(), Tile(3000, 3000)) == 'repath'
        assert world.dialogue.chosen == []
        assert world.walk._suppressed_teleports == ['glory']


def test_a_jewellery_rub_that_never_opens_dialogue_has_a_bounded_wait():
    with TransportWorld() as world:
        add_glory(world)
        assert world.take(glory(), Tile(3000, 3000)) == 'repath'
        assert world.now >= walker.TELEPORT_DIALOGUE_MS
        assert world.dialogue.chosen == []
        assert world.interactions == [('Amulet of glory(4)', 'Rub')]


def test_missing_or_unrubbable_jewellery_is_rejected_without_an_item_action():
    for missing in [True, False]:
        with TransportWorld() as world:
            item = add_glory(world)
            if missing:
                world.held = []
            else:
                item.ops = ['Wear']
            assert world.take(glory(), Tile(3000, 3000)) == 'repath'
            assert world.interactions == [] and world.waits == []


def test_a_ship_refuses_departure_without_the_fare():
    with TransportWorld() as world:
        add_ship(world)
        world.coins = 29
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'repath'
        assert world.interactions == [] and world.waits == []


def test_a_ship_falls_back_to_talking_and_answers_the_fare_dialogue():
    with TransportWorld() as world:
        captain = add_ship(world)

        def talk(action):
            if action == 'Pay-fare':
                return False
            world.events.append(('dialogue', (['No thanks.', 'Yes please.'], [])))
            return True

        captain.on_interact = talk
        world.dialogue.on_choose = lambda choice: world.events.append(('land', Tile(3000, 3000, 1)))
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'crossed'
        assert world.interactions == [('Captain', 'Pay-fare'), ('Captain', 'Talk-to')]
        assert world.dialogue.chosen == ['Yes please.']
        assert world.here == Tile(3000, 3000, 1)


def test_a_missing_captain_does_not_start_a_ship_dialogue():
    with TransportWorld() as world:
        add_ship(world)
        world.npc_items = []
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'repath'
        assert world.interactions == [] and world.waits == []


def test_a_captain_who_never_sends_dialogue_or_a_landing_does_not_hang_the_walk():
    with TransportWorld() as world:
        add_ship(world)
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'repath'
        assert len(world.waits) == walker.SHIP_DIALOGUE_STEPS
        assert world.dialogue.chosen == []
        assert world.hop.transport is not None


def test_a_ship_must_land_on_the_expected_level_and_near_the_expected_pier():
    for landing in [Tile(3000, 3000, 0), Tile(3010, 3000, 1)]:
        with TransportWorld() as world:
            captain = add_ship(world)
            world.spell_landing = landing

            def land_elsewhere(action):
                world.events.append(('land', world.spell_landing))
                return True

            captain.on_interact = land_elsewhere
            assert world.take(ship(), Tile(3000, 3000, 1)) == 'repath'
            assert len(world.waits) == walker.SHIP_DIALOGUE_STEPS
            assert world.hop.transport is not None


def test_a_completed_quest_can_waive_a_crossings_fare():
    with TransportWorld() as world:
        captain = add_ship(world)
        world.crossings[0]['questWaivesItems'] = 'Prince Ali Rescue'
        world.quest_statuses['Prince Ali Rescue'] = 'complete'
        world.coins = 0
        captain.on_interact = world.sail
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'crossed'
        assert world.interactions == [('Captain', 'Pay-fare')]


def test_a_crossing_checks_its_skill_requirement_before_interacting():
    with TransportWorld() as world:
        add_ship(world)
        world.crossings[0]['requiresSkill'] = {'name': 'Agility', 'level': 50}
        world.skill_levels['Agility'] = 49
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'repath'
        assert world.interactions == [] and world.waits == []


def test_a_roaming_captain_can_be_found_near_the_player_instead_of_the_baked_stand():
    with TransportWorld() as world:
        captain = add_ship(world)
        captain.position = Tile(3211, 3200)
        captain.on_interact = world.sail
        assert world.take(ship(), Tile(3000, 3000, 1)) == 'crossed'
        assert world.interactions == [('Captain', 'Pay-fare')]


def test_quest_point_crossings_fail_closed_and_settle_greetings_after_arrival():
    for points in [0, 31, 32]:
        for arriving in [False, True]:
            with TransportWorld() as world:
                world.quest_points = points
                approach = Tile(3200, 3200)
                transport = {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3200, 'loc_z': 3200}
                step = PathTile(3201, 3200, 0, transport)
                crossing = {'locName': 'Door', 'action': 'Open', 'minQuestPoints': 32,
                            'toTile': {'x': 3201, 'z': 3200, 'level': 0}, 'arrivalRadius': 0,
                            'settleDialogueAfterArrival': True}
                door = Entity(world, 'Door', ['Open'])

                def enter(action):
                    if arriving:
                        world.events.append(('land', Tile(3201, 3200)))
                    world.events.append(('dialogue', ([], ['Welcome to the guild'])))
                    return True

                door.on_interact = enter
                world.loc_items = [door]
                result = world.run(walker._Traversal()._special_crossing(approach, step, crossing, world.logs.append))
                assert result == (points >= 32 and arriving)
                if points < 32:
                    assert world.interactions == []
                elif arriving:
                    assert world.dialogue.continued == 1 and not world.dialogue.open


def test_guild_crossing_lookup_drives_both_directions():
    crossings = [{'x': 3191, 'z': 3363, 'level': 0, 'locName': 'Door', 'action': 'Open',
                  'toTile': {'x': 3191, 'z': z, 'level': 0}, 'arrivalRadius': 0,
                  'exactApproach': True, 'minQuestPoints': 32, 'settleDialogueAfterArrival': z == 3362}
                 for z in [3362, 3363]]
    for crossing in crossings:
        with TransportWorld() as world:
            world.quest_points = 32
            dest = crossing['toTile']
            world.here = Tile(3191, 3363 if dest['z'] == 3362 else 3362)
            transport = {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3191, 'loc_z': 3363}
            step = PathTile(dest['x'], dest['z'], dest['level'], transport)
            world.crossings.extend(crossings)
            door = Entity(world, 'Door', ['Open'], Tile(3191, 3363))

            def enter(action):
                world.events.append(('land', Tile(dest['x'], dest['z'], dest['level'])))
                if dest['z'] == 3362:
                    world.events.append(('dialogue', ([], ['Welcome to the guild'])))
                return True

            door.on_interact = enter
            world.loc_items = [door]
            assert world.run(walker._Traversal()._handle_transport(world.here, step, world.logs.append))
            assert world.here == Tile(dest['x'], dest['z'], dest['level'])
            assert world.dialogue.continued == (1 if dest['z'] == 3362 else 0)


class RetryNavigator:
    def __init__(self, world, failure):
        self.world = world
        self.failure = failure
        self.returns = 0

    def walk_to(self, dest, radius, timeout_ms):
        assert self.world.here == self.failure
        assert radius == 0
        self.returns += 1
        self.world.events.append(('land', dest))
        yield execution.Ticks(1)
        return True


def test_failed_agility_crossings_wait_for_their_landing_and_bound_retries():
    for mode in ['retry', 'exhausted', 'no-landing', 'delayed-landing', 'stale-message', 'unacknowledged']:
        with TransportWorld() as world:
            approach = Tile(3200, 3200)
            failure = Tile(3200, 3202)
            transport = {'kind': 'shortcut', 'loc_name': 'Log balance', 'action': 'Walk-across', 'loc_x': 3200, 'loc_z': 3200}
            step = PathTile(3204, 3200, 0, transport)
            crossing = {'locName': 'Log balance', 'action': 'Walk-across', 'exactApproach': True,
                        'toTile': {'x': 3204, 'z': 3200, 'level': 0}, 'arrivalRadius': 0,
                        'retryOnGameMessage': {'message': {'pattern': 'lose your footing', 'flags': 'i'},
                                              'attempts': 3, 'reason': 'Agility roll failed',
                                              'landingTile': {'x': 3200, 'z': 3202, 'level': 0}}}
            attempts = []
            nav = RetryNavigator(world, failure)
            world.saved.append((walker, 'direct_navigator', walker.direct_navigator))
            walker.direct_navigator = nav
            if mode == 'stale-message':
                world.messages.append('You lose your footing')
            if mode == 'delayed-landing':
                def advance():
                    if world.ticks == 3:
                        world.here = failure
                world.on_advance = advance

            def cross(action):
                attempts.append(world.here)
                if mode == 'unacknowledged':
                    return True
                if mode == 'exhausted' or (mode != 'stale-message' and len(attempts) == 1):
                    world.events.append(('message', 'You lose your footing'))
                    if mode not in ['no-landing', 'delayed-landing']:
                        world.events.append(('land', failure))
                else:
                    world.events.append(('land', Tile(3204, 3200)))
                return True

            loc = Entity(world, 'Log balance', ['Walk-across'])
            loc.on_interact = cross
            world.loc_items = [loc]
            result = world.run(walker._Traversal()._special_crossing(approach, step, crossing, world.logs.append))
            assert result == (mode in ['retry', 'delayed-landing', 'stale-message'])
            assert len(attempts) == (3 if mode == 'exhausted' else (2 if mode in ['retry', 'delayed-landing'] else 1))
            assert all([tile == approach for tile in attempts])
            assert nav.returns == (2 if mode == 'exhausted' else (1 if mode in ['retry', 'delayed-landing'] else 0))


def test_python_requirement_checks_preserve_quest_point_counts():
    requirement = {'minQuestPoints': 32}
    assert routes.meets_requires(requirement, {}) == (False, 'need 32 quest points (have 0)')
    assert routes.meets_requires(requirement, {'quest_points': 31})[0] is False
    assert routes.meets_requires(requirement, {'quest_points': 32}) == (True, None)


class RefusedCrossingWorld(TransportWorld):
    def find_world_path(self, text):
        request = json.loads(text)
        self.requests.append(request)
        first = {'kind': 'door', 'loc_id': 1516, 'loc_name': 'Large door', 'action': 'Open', 'loc_x': 3217, 'loc_z': 3218}
        second = {'kind': 'door', 'loc_id': 1519, 'loc_name': 'Large door', 'action': 'Open', 'loc_x': 3217, 'loc_z': 3219}
        points = [{'x': 3217, 'z': 3218, 'level': 0}]
        if [3217, 3218] in request['avoid_doors']:
            points.append({'x': 3217, 'z': 3219, 'level': 0})
            points.append({'x': 3216, 'z': 3219, 'level': 0, 'transport': second})
            points.append({'x': 3216, 'z': 3218, 'level': 0})
        else:
            points.append({'x': 3216, 'z': 3218, 'level': 0, 'transport': first})
        return json.dumps({'ok': True, 'cost': 6 if len(points) == 4 else 4, 'expanded': 20, 'waypoints': points})


def test_walk_replans_around_a_refused_crossing_and_arrives_via_the_alternate():
    with RefusedCrossingWorld() as world:
        world.here = Tile(3217, 3218)
        primary = Entity(world, 'Large door', ['Open'], Tile(3217, 3218), id=1516)
        alternate = Entity(world, 'Large door', ['Open'], Tile(3217, 3219), id=1519)
        world.loc_items = [primary, alternate]
        attempted = []

        def refuse(action):
            attempted.append(1516)
            world.events.append(('message', 'The door is locked.'))
            return True

        def open_alternate(action):
            attempted.append(1519)
            world.events.append(('open', alternate))
            return True

        primary.on_interact = refuse
        alternate.on_interact = open_alternate
        walk = walker._Traversal()
        assert world.run(walk.walk_to(Tile(3216, 3218), radius=0, timeout_ms=30000,
                                      use_teleport_catalog=False, bank_item_counts={}, log=world.logs.append))
        assert walk.last_outcome == 'arrived'
        assert world.here == Tile(3216, 3218)
        assert attempted == [1516, 1519]
        assert len(world.requests) == 2
        assert world.requests[0]['avoid_doors'] == []
        assert world.requests[1]['avoid_doors'] == [[3217, 3218]]
        assert walk._avoid_doors == [[3217, 3218]]
        assert primary.ops == ['Open']
        assert alternate.ops == ['Close']


def test_arrival_at_the_door_approach_hands_off_on_the_first_tick():
    with TransportWorld() as world:
        transport = {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3202, 'loc_z': 3200}
        world.route = [{'x': 3200, 'z': 3200, 'level': 0}, {'x': 3202, 'z': 3200, 'level': 0},
                       {'x': 3203, 'z': 3200, 'level': 0, 'transport': transport}]
        door = Entity(world, 'Door', ['Open'], Tile(3202, 3200))
        handoff = []
        def open_door(action):
            handoff.append((world.ticks, world.here))
            world.events.append(('open', door))
            return True
        door.on_interact = open_door
        world.loc_items = [door]
        walk = walker._Traversal()
        assert world.run(walk.walk_to(Tile(3203, 3200), radius=0, timeout_ms=10000,
                                     use_teleport_catalog=False, bank_item_counts={}))
        assert handoff == [(1, Tile(3202, 3200))]
        assert world.here == Tile(3203, 3200)
        assert world.interactions == [('Door', 'Open')]


def test_absent_open_doors_require_acknowledged_landing_and_settle_greetings():
    for mode in ['arrive', 'refused', 'already-arrived', 'no-greeting']:
        with TransportWorld() as world:
            approach = Tile(3200, 3200)
            goal = Tile(3201, 3200)
            world.passable = True
            world.walk_ack = mode != 'refused'
            transport = {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3200, 'loc_z': 3200}
            step = PathTile(goal.x, goal.z, 0, transport)
            settle = mode != 'no-greeting'
            crossing = {'locName': 'Door', 'action': 'Open', 'toTile': {'x': goal.x, 'z': goal.z, 'level': 0},
                        'arrivalRadius': 0, 'settleDialogueAfterArrival': settle}
            opened = [False]
            def advance():
                if settle and not opened[0] and world.here == goal:
                    opened[0] = True
                    world.dialogue.open = True
                    world.dialogue.lines = ['Welcome']
            world.on_advance = advance
            if mode in ['already-arrived', 'no-greeting']:
                world.here = goal
                advance()
            result = world.run(walker._Traversal()._special_crossing(approach, step, crossing, world.logs.append))
            assert result == (mode != 'refused')
            if result:
                assert world.here == goal and not world.dialogue.open
                assert world.dialogue.continued == (1 if settle else 0)
            assert world.interactions == []


def test_failure_dialogue_is_bounded_and_interruptible_before_retrying():
    from helpers import FakeModule
    for interrupted in [False, True]:
        with TransportWorld() as world:
            approach = Tile(3200, 3200)
            transport = {'kind': 'shortcut', 'loc_name': 'Stone', 'action': 'Jump-from', 'loc_x': 3200, 'loc_z': 3200}
            step = PathTile(3205, 3200, 0, transport)
            crossing = {'locName': 'Stone', 'action': 'Jump-from', 'toTile': {'x': 3205, 'z': 3200, 'level': 0},
                        'arrivalRadius': 0, 'retryOnGameMessage': {'message': 'you fall!', 'attempts': 4}}
            stone = Entity(world, 'Stone', ['Jump-from'])
            def fail(action):
                world.events.append(('message', 'You fall!'))
                world.events.append(('dialogue', ([] if interrupted else ['Unexpected option'], ['Fall'])))
                return True
            stone.on_interact = fail
            world.loc_items = [stone]
            world.saved.append((walker, 'event_signal', walker.event_signal))
            walker.event_signal = FakeModule(pending=lambda: interrupted and world.ticks >= 2)
            def advance():
                if interrupted and world.ticks >= 2:
                    world.dialogue.open = True
            world.on_advance = advance
            assert not world.run(walker._Traversal()._special_crossing(approach, step, crossing, world.logs.append))
            assert world.interactions == [('Stone', 'Jump-from')]
            assert world.ticks == (2 if interrupted else 13)


def test_exact_crossing_approach_failure_or_missing_door_never_claims_a_crossing():
    from helpers import FakeModule
    for disappear in [False, True]:
        with TransportWorld() as world:
            approach = Tile(3201, 3200)
            transport = {'kind': 'door', 'loc_name': 'Door', 'action': 'Open', 'loc_x': 3201, 'loc_z': 3200}
            step = PathTile(3202, 3200, 0, transport)
            crossing = {'locName': 'Door', 'action': 'Open', 'exactApproach': True,
                        'toTile': {'x': 3202, 'z': 3200, 'level': 0}, 'arrivalRadius': 0}
            world.loc_items = [Entity(world, 'Door', ['Open'], approach)]
            def navigate(target, radius, timeout):
                assert target == approach and radius == 0
                yield execution.Ticks(1)
                if disappear:
                    world.here = approach
                    world.loc_items = []
                    world.passable = True
                return disappear
            world.saved.append((walker, 'direct_navigator', walker.direct_navigator))
            walker.direct_navigator = FakeModule(walk_to=navigate)
            assert not world.run(walker._Traversal()._special_crossing(Tile(3201, 3200), step, crossing, world.logs.append))
            assert world.interactions == []
            assert world.here != Tile(3202, 3200)

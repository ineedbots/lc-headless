"""Live route snapshots enforce Entrana's carried and worn equipment gate."""

import rs2004.traversal as walker
import rs2004.routeplan as routes
from coverage_world import PatchWorld
from helpers import FakeModule


def test_entrana_route_state_tracks_carried_worn_and_removed_gear():
    carried = []
    worn = []
    gate = {'forbidEntranaRestricted': True}
    with PatchWorld() as world:
        world.patch(walker, '_core', FakeModule(get_max_stat=lambda index: 60, is_members=lambda: True))
        world.patch(walker, 'quests', FakeModule(all=lambda: [], points=lambda: 0))
        world.patch(walker, 'inventory', FakeModule(items=lambda: carried, free=lambda: 28 - len(carried)))
        world.patch(walker, 'equipment', FakeModule(items=lambda: worn))
        for name, restricted in [('Body rune', False), ('Bread', False), ('Ice gloves', False), ('Knife', False),
                                 ('Bronze axe', True), ('Bronze dagger', True), ('Iron platebody', True)]:
            item = FakeModule(name=name, count=1)
            carried.append(item)
            state = walker.world_state()
            assert state['entrana_restricted_gear'] == restricted
            assert routes.meets_requires(gate, state)[0] == (not restricted)
            carried.clear()
            worn.append(item)
            assert walker.world_state()['entrana_restricted_gear'] == restricted
            worn.clear()
            assert not walker.world_state()['entrana_restricted_gear']


def test_virtual_withdrawal_cannot_plan_an_entrana_crossing_with_a_weapon():
    state = {'items': {'Body rune': 1}, 'worn': {}, 'entrana_restricted_gear': False}
    virtual = routes.virtualize_with_items(state, {'Bronze sword': 1})
    assert virtual['can_slash_web']
    assert virtual['entrana_restricted_gear']
    assert not routes.meets_requires({'forbidEntranaRestricted': True}, virtual)[0]
    assert not state['entrana_restricted_gear']
    knife = routes.virtualize_with_items(state, {'Knife': 1})
    assert knife['can_slash_web'] and not knife['entrana_restricted_gear']

"""P8 revision-289 minigame targets and exact scene geometry."""

import _core
from rs2004.mortton.data import ID, SHADE_TIERS, KEY_CHESTS
from rs2004.mortton.route import CATACOMB_DOORS, CHEST_ROOMS
from rs2004.mortton.minigame import PYRES
from rs2004.market.catalog import live_catalog, noted_id


def targets():
    for tier in SHADE_TIERS:
        npc = reader.npc_type(tier.shade)
        assert npc.name == tier.name + ' Shade', tier.name
        assert 'Attack' in npc.ops
    catalog = live_catalog()
    for id in [1513, 3448, 379, 139, 141, 143]:
        assert noted_id(catalog, id) is not None, str(id)
    assert reader.item_type(ID.MAGIC_PYRE_LOGS).name == 'Magic pyre logs'
    for key in KEY_CHESTS:
        assert 'key' in reader.item_type(key.id).name.lower()


def geometry():
    placed = _core.square_locs(54, 151, 0)
    misplaced = []
    for door in CATACOMB_DOORS:
        kind = reader.loc_type(door.id)
        assert 'door' in kind.name.lower(), str(door.id)
        assert 'Open' in kind.ops
        assert door.at.distance_to(door.across) == 1
    for key in KEY_CHESTS:
        room = CHEST_ROOMS[key.id]
        kind = reader.loc_type(key.chest_id)
        assert 'chest' in kind.name.lower() and 'Open' in kind.ops, str(key.id)
        assert room.tile.level == 0 and room.tile.z >= 9664
        matches = [loc for loc in placed if loc[2] == key.chest_id]
        if not any([loc[0] + 3456 == room.tile.x and loc[1] + 9664 == room.tile.z for loc in matches]):
            misplaced.append(str(key.id) + ': expected ' + str(room.tile) + ', cache placements ' + str(matches))
    assert not misplaced, '; '.join(misplaced)
    assert reader.loc_type(ID.PYRE_EMPTY).name.lower() == 'funeral pyre'
    assert 'Light' in reader.loc_type(ID.PYRE_BONES).ops


test('shade variants and renewable noted supplies match the cache', targets)
test('catacomb doors, matching chests and pyres offer the scripted operations', geometry)

import json
from rs2004 import execution
from rs2004.game import game
from rs2004.geometry import Tile
from rs2004.items import inventory, equipment
from rs2004.traversal import traversal, world_state
started = False
START = Tile(3093, 3244, 0)
DEST = Tile(2828, 3345, 0)

def loop():
    global started
    if started:
        return 600
    started = True
    case = settings.get('AIOQuester', {}).get('e2e_case')
    passed = False
    detail = ''
    evidence = {}
    try:
        assert game.tile() == START
        restricted = world_state()['entrana_restricted_gear']
        assert restricted == (case in ['p', 'w']), 'incorrect live equipment restriction'
        reached = yield from traversal.walk_to(DEST, radius=2, timeout_ms=180000,
            use_teleport_catalog=False, bank_item_counts={}, log=log)
        at = game.tile()
        evidence = {'outbound_result': reached, 'outcome': traversal.last_outcome,
                    'reason': traversal.last_reason, 'outbound_tile': str(at)}
        if case in ['g', 'i']:
            assert reached and at.level == 0 and at.distance_to(DEST) <= 2, 'generic walker did not disembark on Entrana'
            returned = yield from traversal.walk_to(START, radius=2, timeout_ms=180000,
                use_teleport_catalog=False, bank_item_counts={}, log=log)
            assert returned and game.tile().level == 0 and game.tile().distance_to(START) <= 2, 'return crossing did not disembark at Port Sarim'
            evidence['returned'] = True
            evidence['return_tile'] = str(game.tile())
        else:
            assert not reached and at == START, 'restricted route attempted movement'
            assert not (at.level == 0 and 2800 <= at.x <= 2880 and 3328 <= at.z <= 3395), 'restricted character reached Entrana'
            if case == 'p':
                assert inventory.contains('Bronze axe')
            else:
                assert case == 'w' and any([i.name == 'Bronze dagger' for i in equipment.items()])
            evidence['restricted_gear_retained'] = True
        passed = True
    except Exception as error:
        detail = str(error)
    log('E2E_RESULT ' + json.dumps({'case': case, 'name': game.my_name(), 'passed': passed,
                                  'detail': detail, 'evidence': evidence}))
    stop_account()
    return 600

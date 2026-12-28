"""Sheep Shearer: rs2b0t's api/ai/quests/defs/sheepshearer.ts (MIT, see thirdparty/rs2b0t). Twenty balls of wool,
bought near East Ardougne or sheared at Fred's pen and spun in Lumbridge, for Fred the Farmer."""

from rs2004.geometry import Tile
from rs2004.quests.data import quest_record
from rs2004.quests.engine.types import QuestModule, quest_step
from rs2004.quests.exec.primitives import NpcStop
from rs2004.quests.exec.wool import WoolSites, buy_wool, gather_wool

__all__ = ['FRED', 'BALLS_NEEDED', 'SITES', 'gather_balls', 'decide', 'sheepshearer']

FRED = NpcStop('Fred the Farmer', Tile(3189, 3273, 0), 6, ["I'm looking for a quest.", 'Yes okay. I can do that.'])
BALLS_NEEDED = 20

SITES = WoolSites(Tile(3197, 3266, 0), Tile(3209, 3213, 1), Tile(3152, 3306, 0), 'spin wool at Lumbridge Castle')


def gather_balls(snap, need=20):
    buy = buy_wool(snap, need, SITES.pen)
    if buy is not None:
        if snap.free_slots is not None and snap.free_slots < need:
            return quest_step('deposit', keep=['coins', 'ball of wool', 'shears'], reason=f'room for {need} balls of wool')
        return buy
    return gather_wool(snap, need, SITES)


def decide(snap):
    if snap.journal == 'complete':
        return quest_step('done')
    if snap.journal == 'unknown':
        return quest_step('wait', reason='quest journal not loaded')
    if snap.journal == 'not_started':
        return quest_step('talk', stop=FRED)
    if snap.inv.get('ball of wool', 0) > 0:
        return quest_step('talk', stop=FRED)
    return gather_balls(snap, BALLS_NEEDED)


sheepshearer = QuestModule(
    record=quest_record('sheep'),
    bank='nearest',
    coin_float=0,
    tools=['shears', 'wool', 'coins'],
    gather={'ball of wool': gather_balls},
    decide=decide,
)

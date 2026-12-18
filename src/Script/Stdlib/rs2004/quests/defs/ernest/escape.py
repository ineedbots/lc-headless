"""Ported from rs2b0t's src/bot/api/ai/quests/defs/ernest/escape.ts (MIT, see thirdparty/rs2b0t)."""

from rs2004.catalogs.record import Record

__all__ = ['DOOR_OPEN', 'DOOR_ROOMS', 'LEVER_ROOM', 'exit_distance', 'all_lever_states', 'belief_key', 'observe_lever', 'observe_door', 'flip_lever', 'next_escape_move']

# Why: a restarted process, or a chain that stalled mid-maze, stands in a room with no record of the levers, and the ladder that resets them is behind doors those levers lock.
# Why: Inspect reads a lever without moving it and a locked door changes nothing, so the search narrows the 64 lever states by what the server says.
BIT = {'A': 1 << 0, 'B': 1 << 1, 'C': 1 << 2, 'D': 1 << 3, 'E': 1 << 4, 'F': 1 << 5}
A = BIT['A']
B = BIT['B']
C = BIT['C']
D = BIT['D']
E = BIT['E']
F = BIT['F']
DOOR_OPEN = {
    '1to2': lambda b: not (b & A) and not (b & B) and not not (b & D) and not not (b & E) and not not (b & F),
    '2to3': lambda b: not (b & B) and not not (b & D) and not not (b & F),
    '4to5': lambda b: not not (b & A) and not not (b & B) and not not (b & D),
    '5to6': lambda b: not not (b & D),
    '8to9': lambda b: not (b & E) and not not (b & F),
    '2to5': lambda b: not (b & A) and not (b & B) and not not (b & C) and not not (b & D) and not (b & E) and not not (b & F),
    '3to6': lambda b: not (b & B) and not not (b & D) and not (b & F),
    '4to7': lambda b: not not (b & A) and not not (b & B) and not (b & C) and not (b & D) and not (b & E) and not (b & F),
    '5to8': lambda b: (not (b & C) and not not (b & D)) or (not (b & A) and not (b & B) and not not (b & C) and not not (b & D) and not (b & E) and not not (b & F)),
}
DOOR_ROOMS = {
    '1to2': ['r1r4', 'r2'],
    '2to3': ['r2', 'r3'],
    '4to5': ['r1r4', 'r5'],
    '5to6': ['r5', 'r6'],
    '8to9': ['entry', 'r9'],
    '2to5': ['r2', 'r5'],
    '3to6': ['r3', 'r6'],
    '4to7': ['r1r4', 'entry'],
    '5to8': ['r5', 'entry'],
}
LEVER_ROOM = {'A': 'entry', 'B': 'entry', 'C': 'r1r4', 'D': 'r1r4', 'E': 'r3', 'F': 'r3'}
ROOMS = ['entry', 'r1r4', 'r2', 'r5', 'r3', 'r6', 'r9']
LEVERS = list(BIT.keys())
STATES = 64


def levers_in(room):
    return [l for l in LEVERS if LEVER_ROOM[l] == room]


def doors_from(room):
    out = []
    for door, pair in DOOR_ROOMS.items():
        a, b = pair
        if a == room:
            out.append(Record({'door': door, 'to': b}))
        elif b == room:
            out.append(Record({'door': door, 'to': a}))
    return out


dist_cache = None


def exit_distance(room, bits):
    """Fewest pulls and crossings from (room, levers) to the ladder's room; Infinity where none leads there."""
    global dist_cache
    if not dist_cache:
        dist = {_k: _v for _k, _v in [[r, [(0 if r == 'entry' else float('inf'))] * STATES] for r in ROOMS]}
        changed = True
        while changed:
            changed = False
            for r in ROOMS:
                row = dist.get(r)
                for s in range(STATES):
                    best = row[s]
                    for l in levers_in(r):
                        best = min(best, 1 + row[s ^ BIT[l]])
                    for d in doors_from(r):
                        if DOOR_OPEN.get(d.door)(s):
                            best = min(best, 1 + dist.get(d.to)[s])
                    if best < row[s]:
                        row[s] = best
                        changed = True
        dist_cache = dist
    return dist_cache.get(room)[bits]


def all_lever_states():
    return list(range(STATES))


def belief_key(room, states):
    return f"{room}:{','.join([str(s) for s in states])}"


def observe_lever(states, lever, down):
    """Keep the states that agree with "The lever is up/down."""
    return [s for s in states if ((s & BIT[lever]) != 0) == down]


def observe_door(states, door, opened):
    """Keep the states that agree with a door that opened or answered "This door is locked."""
    return [s for s in states if DOOR_OPEN.get(door)(s) == opened]


def flip_lever(states, lever):
    """Every state with this lever flipped; a pull whose message never came gets the union of both."""
    return [s ^ BIT[lever] for s in states]


def mean(values):
    return sum([b for b in values]) / len(values)


def next_escape_move(room, states, seen=None):
    """The next probe or move out of the basement: inspect what is unknown here, then the move whose outcomes are nearest the ladder on average."""
    if seen is None:
        seen = set()
    if room == 'entry':
        return Record({'kind': 'climb'})
    if len(states) == 0:
        return Record({'kind': 'stuck', 'reason': f'no lever state fits what the doors and levers of {room} said'})
    live = [s for s in states if exit_distance(room, s) != float('inf')]
    if len(live) == 0:
        return Record({'kind': 'stuck', 'reason': f'no lever setting leads from {room} back to the ladder'})
    for lever in levers_in(room):
        downs = len([s for s in live if (s & BIT[lever]) != 0])
        if downs > 0 and downs < len(live):
            return Record({'kind': 'inspect', 'lever': lever})
    best = None
    for _item1 in doors_from(room):
        door = _item1.door
        to = _item1.to
        open = observe_door(live, door, True)
        if len(open) == 0:
            continue
        locked = observe_door(live, door, False)
        if (belief_key(to, open) in seen) and (len(locked) == 0 or (belief_key(room, locked) in seen)):
            continue
        score = mean([1 + ((exit_distance(to, s) if DOOR_OPEN.get(door)(s) else exit_distance(room, s))) for s in live])
        if not best or score < best.score:
            best = Record({'move': Record({'kind': 'door', 'door': door, 'to': to}), 'score': score})
    for lever in levers_in(room):
        after = flip_lever(live, lever)
        if (belief_key(room, after) in seen):
            continue
        score = mean([1 + exit_distance(room, s) for s in after])
        if not best or score < best.score:
            best = Record({'move': Record({'kind': 'pull', 'lever': lever}), 'score': score})
    _v2 = (best.move if best is not None else None)
    return (_v2 if _v2 is not None else Record({'kind': 'stuck', 'reason': f'every probe from {room} repeats one already made'}))

"""Intentional quest rests do not consume the automatic recovery idle deadline."""

import time
from rs2004 import execution

_rested = 0


def rest_until(cond, ms):
    global _rested
    started = time.time() * 1000
    try:
        result = yield from execution.delay_until(cond, ms)
    except Exception:
        _rested += max(0, time.time() * 1000 - started)
        raise
    _rested += max(0, time.time() * 1000 - started)
    return result


def take_rest():
    global _rested
    result = _rested
    _rested = 0
    return result

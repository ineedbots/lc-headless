from typing import Any

FIGHT_STALL_EATS: Any
FIGHT_CLICK_MIN_MS: Any
FIGHT_CLICK_IDLE_MS: Any
FIGHT_CLICK_ANY_MS: Any
FIGHT_UNHIT_MS: Any
FIGHT_STUCK_MS: Any
FIGHT_RETARGET_UNHIT_MS: Any
FIGHT_RETARGET_STUCK_MS: Any
FIGHT_RETARGET_MAX: Any
FIGHT_UNREACHABLE_MS: Any
def fight_eat_line(max_hp: int, peak_hit: int) -> Any: ...
def start_gate(hp: int, max_hp: int, food: Any, peak_hit: int) -> Any: ...

class FightWatch:
    def __init__(self, peak_hit: int, priced: Any) -> None: ...
    def observe(self, now: int, v: Any) -> Any: ...
    def clicked(self, now: int) -> Any: ...

def decide_fight(r: Any, own: Any = None) -> Any: ...

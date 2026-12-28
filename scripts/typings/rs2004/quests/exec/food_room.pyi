from typing import Callable, Optional, Sequence
from __builtins__ import Wait

def eat_for_slots(need: int, log: Callable[[str], None], foods: Optional[Sequence[str]] = None) -> Wait[bool]: ...

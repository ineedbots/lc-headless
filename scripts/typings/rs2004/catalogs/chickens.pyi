from typing import Any, Optional
from __builtins__ import Tile
from rs2004.catalogs.record import Record

CHICKEN_LOCATIONS: list[Record]
CHICKEN_LOCATION_OPTIONS: list[str]

def nearest_chicken_location(tile: Tile) -> Record: ...
def resolve_chicken_location(setting: str, start: Tile) -> Optional[Record]: ...

from enum import Enum


class EnvironmentType(str, Enum):
    URBAN = "urban"
    JUNGLE = "jungle"
    ICE_PLANET = "ice_planet"
    NORMAL = "normal"


class FactionAlignment(str, Enum):
    IMPERIUM = "imperium"
    CHAOS = "chaos"
    XENOS = "xenos"


class MissionStatus(str, Enum):
    PENDING = "pending"
    COMPLETED = "completed"
    DRAW = "draw"


class MatchResult(str, Enum):
    VICTORY = "victory"
    DEFEAT = "defeat"
    DRAW = "draw"

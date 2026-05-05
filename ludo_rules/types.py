"""Enums and small value types used throughout the rules engine."""

from __future__ import annotations

from enum import Enum, auto


class Color(Enum):
    """The four standard Ludo colors, ordered around the board clockwise."""

    RED = "red"
    GREEN = "green"
    YELLOW = "yellow"
    BLUE = "blue"

    @property
    def index(self) -> int:
        """Index 0..3 used for board geometry calculations."""
        return _COLOR_INDEX[self]


_COLOR_INDEX: dict[Color, int] = {
    Color.RED: 0,
    Color.GREEN: 1,
    Color.YELLOW: 2,
    Color.BLUE: 3,
}


class TokenLocation(Enum):
    """Where on the board a token currently is."""

    YARD = auto()
    TRACK = auto()
    HOME_COLUMN = auto()
    FINISHED = auto()


class GameMode(Enum):
    """The five supported gameplay modes."""

    CLASSIC = "classic"
    QUICK = "quick"
    MAGIC = "magic"
    MASTER = "master"
    SIX_ROLL = "six_roll"


class PlayerSetup(Enum):
    """How many human/AI seats and their team configuration."""

    ONE_V_ONE = "1v1"
    TWO_V_TWO = "2v2"
    FOUR_FFA = "4ffa"

    @property
    def player_count(self) -> int:
        return {
            PlayerSetup.ONE_V_ONE: 2,
            PlayerSetup.TWO_V_TWO: 4,
            PlayerSetup.FOUR_FFA: 4,
        }[self]


class PlayerSeat(Enum):
    """Each color sits in one of the four seats around the board."""

    RED = "red"
    GREEN = "green"
    YELLOW = "yellow"
    BLUE = "blue"


class MagicEffect(Enum):
    """Power-ups that can be triggered in Magic mode."""

    SHIELD = "shield"
    DOUBLE_ROLL = "double_roll"
    TELEPORT_FORWARD = "teleport_forward"
    SWAP = "swap"
    SEND_HOME = "send_home"


class Winner(Enum):
    """Identifies who has won a finished game."""

    NONE = "none"
    RED = "red"
    GREEN = "green"
    YELLOW = "yellow"
    BLUE = "blue"
    TEAM_A = "team_a"
    TEAM_B = "team_b"

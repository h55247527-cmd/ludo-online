"""Board geometry: track length, safe squares, color start/entry squares."""

from __future__ import annotations

from ludo_rules.types import Color

MAIN_TRACK_LENGTH: int = 52
"""Number of squares on the main perimeter track."""

HOME_COLUMN_SIZE: int = 5
"""Number of home-column squares, *including* the center finish square."""

TOTAL_TRACK_DISTANCE: int = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE
"""Total number of steps from start square to finish (after entering yard)."""

# Each color's start square position on the main track. Tokens emerge here
# when leaving the yard. Spacing of 13 follows the standard cross board.
_COLOR_START: dict[Color, int] = {
    Color.RED: 0,
    Color.GREEN: 13,
    Color.YELLOW: 26,
    Color.BLUE: 39,
}

# Each color's entry square -- the last main-track square before the home
# column. From here, one more step takes the token into home_column[0].
_COLOR_ENTRY: dict[Color, int] = {
    color: (start - 1) % MAIN_TRACK_LENGTH for color, start in _COLOR_START.items()
}

# Safe squares (star squares) on the main track. Tokens here cannot be
# captured. Includes each color's start square plus four additional stars
# spaced evenly between them.
SAFE_SQUARES: frozenset[int] = frozenset({0, 8, 13, 21, 26, 34, 39, 47})


def color_start_square(color: Color) -> int:
    """Return the main-track position where ``color`` enters the board."""
    return _COLOR_START[color]


def color_entry_square(color: Color) -> int:
    """Return the main-track position from which ``color`` enters its home column."""
    return _COLOR_ENTRY[color]


def absolute_track_position(color: Color, steps_from_start: int) -> int:
    """Convert a token's ``steps_from_start`` into an absolute main-track index.

    Only valid when the token is on the main track (``0 <= steps_from_start < MAIN_TRACK_LENGTH``).
    """
    if not 0 <= steps_from_start < MAIN_TRACK_LENGTH:
        raise ValueError(
            f"steps_from_start must be in [0, {MAIN_TRACK_LENGTH}), got {steps_from_start}"
        )
    return (color_start_square(color) + steps_from_start) % MAIN_TRACK_LENGTH


def is_safe_square(absolute_position: int) -> bool:
    """Return whether the given absolute main-track square is a safe square."""
    return absolute_position in SAFE_SQUARES

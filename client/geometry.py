"""Pure-Python coordinate math for the Ludo board.

This module has *no* pygame dependency so it can be unit-tested in CI.
The board is laid out on a 15x15 grid (`BOARD_GRID_SIZE`). Each cell is
``CELL_PIXELS`` pixels square. The four colors sit in the four corners:

* RED    — top-left yard       (cols 0-5, rows 0-5)
* GREEN  — top-right yard      (cols 9-14, rows 0-5)
* YELLOW — bottom-right yard   (cols 9-14, rows 9-14)
* BLUE   — bottom-left yard    (cols 0-5, rows 9-14)

The main track is a single 52-cell loop traced clockwise around the cross
made by rows 6-8 and cols 6-8.
"""

from __future__ import annotations

from ludo_rules import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH, Color, TokenLocation
from ludo_rules.state import Token

BOARD_GRID_SIZE: int = 15
CELL_PIXELS: int = 40

# ---------- Main track --------------------------------------------------

# 52 (col, row) coordinates traced clockwise. Index 0 is RED's start
# square; the four colors enter the loop at indices 0, 13, 26, 39.
MAIN_TRACK_COORDS: list[tuple[int, int]] = [
    (1, 6), (2, 6), (3, 6), (4, 6), (5, 6),         # 0-4: leaving RED yard
    (6, 5), (6, 4), (6, 3), (6, 2), (6, 1), (6, 0), # 5-10: up the left side of top arm
    (7, 0),                                         # 11: top tip
    (8, 0), (8, 1), (8, 2), (8, 3), (8, 4), (8, 5), # 12-17: down the right side of top arm
    (9, 6), (10, 6), (11, 6), (12, 6), (13, 6),     # 18-22: along top of right arm
    (14, 6),                                        # 23: corner
    (14, 7),                                        # 24: right tip
    (14, 8),                                        # 25: corner
    (13, 8), (12, 8), (11, 8), (10, 8), (9, 8),     # 26-30: along bottom of right arm
    (8, 9), (8, 10), (8, 11), (8, 12), (8, 13),     # 31-35: down right side of bottom arm
    (8, 14),                                        # 36: corner
    (7, 14),                                        # 37: bottom tip
    (6, 14),                                        # 38: corner
    (6, 13), (6, 12), (6, 11), (6, 10), (6, 9),     # 39-43: up left side of bottom arm
    (5, 8), (4, 8), (3, 8), (2, 8), (1, 8),         # 44-48: along bottom of left arm
    (0, 8),                                         # 49: corner
    (0, 7),                                         # 50: left tip
    (0, 6),                                         # 51: corner -- back toward RED start
]

assert len(MAIN_TRACK_COORDS) == MAIN_TRACK_LENGTH


_COLOR_TRACK_START: dict[Color, int] = {
    Color.RED: 0,
    Color.GREEN: 13,
    Color.YELLOW: 26,
    Color.BLUE: 39,
}


def color_start_track_index(color: Color) -> int:
    return _COLOR_TRACK_START[color]


# ---------- Home columns ------------------------------------------------

# Each home column has HOME_COLUMN_SIZE - 1 visible cells; the final
# step lands on the center square (7, 7).
HOME_COLUMN_COORDS: dict[Color, list[tuple[int, int]]] = {
    Color.RED:    [(c, 7) for c in range(1, 1 + HOME_COLUMN_SIZE - 1)],
    Color.GREEN:  [(7, r) for r in range(1, 1 + HOME_COLUMN_SIZE - 1)],
    Color.YELLOW: [(c, 7) for c in range(13, 13 - (HOME_COLUMN_SIZE - 1), -1)],
    Color.BLUE:   [(7, r) for r in range(13, 13 - (HOME_COLUMN_SIZE - 1), -1)],
}

CENTER_COORD: tuple[int, int] = (7, 7)


# ---------- Yard slots --------------------------------------------------

# Four yard slots per color, laid out as a 2x2 in each corner yard.
YARD_SLOT_COORDS: dict[Color, list[tuple[int, int]]] = {
    Color.RED:    [(1, 1), (4, 1), (1, 4), (4, 4)],
    Color.GREEN:  [(10, 1), (13, 1), (10, 4), (13, 4)],
    Color.YELLOW: [(10, 10), (13, 10), (10, 13), (13, 13)],
    Color.BLUE:   [(1, 10), (4, 10), (1, 13), (4, 13)],
}


# ---------- Conversions -------------------------------------------------


def grid_to_pixel(
    col: int, row: int, *, origin_x: int = 0, origin_y: int = 0
) -> tuple[int, int]:
    """Convert a grid (col, row) coordinate to pixel center (x, y)."""
    x = origin_x + col * CELL_PIXELS + CELL_PIXELS // 2
    y = origin_y + row * CELL_PIXELS + CELL_PIXELS // 2
    return x, y


def token_grid_position(token: Token) -> tuple[int, int]:
    """Map a token's logical state to a (col, row) grid cell."""
    loc = token.location
    if loc is TokenLocation.YARD:
        return YARD_SLOT_COORDS[token.color][token.token_index]
    if loc is TokenLocation.TRACK:
        absolute = (color_start_track_index(token.color) + token.steps_from_start) % MAIN_TRACK_LENGTH
        return MAIN_TRACK_COORDS[absolute]
    if loc is TokenLocation.HOME_COLUMN:
        idx = token.steps_from_start - MAIN_TRACK_LENGTH
        return HOME_COLUMN_COORDS[token.color][idx]
    return CENTER_COORD

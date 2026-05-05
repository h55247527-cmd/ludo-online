"""Tests for client board geometry."""

from __future__ import annotations

from client.geometry import (
    BOARD_GRID_SIZE,
    HOME_COLUMN_COORDS,
    MAIN_TRACK_COORDS,
    YARD_SLOT_COORDS,
    color_start_track_index,
    grid_to_pixel,
    token_grid_position,
)
from ludo_rules import (
    HOME_COLUMN_SIZE,
    MAIN_TRACK_LENGTH,
    Color,
)
from ludo_rules.state import Token


def test_main_track_has_52_unique_coords() -> None:
    assert len(MAIN_TRACK_COORDS) == MAIN_TRACK_LENGTH
    assert len(set(MAIN_TRACK_COORDS)) == MAIN_TRACK_LENGTH


def test_main_track_coords_are_inside_grid() -> None:
    for col, row in MAIN_TRACK_COORDS:
        assert 0 <= col < BOARD_GRID_SIZE
        assert 0 <= row < BOARD_GRID_SIZE


def test_color_start_indices_evenly_spaced() -> None:
    starts = [color_start_track_index(c) for c in Color]
    assert starts == [0, 13, 26, 39]


def test_main_track_is_a_loop() -> None:
    """Consecutive cells must be no further than one step apart (orthogonal or diagonal).

    The standard Ludo board has 4 inner-corner transitions where the
    track turns 90° between arms via diagonally adjacent cells, so we
    accept a Manhattan distance of 1 (orthogonal) or 2 (diagonal step).
    """
    diagonal_count = 0
    for i in range(MAIN_TRACK_LENGTH):
        a = MAIN_TRACK_COORDS[i]
        b = MAIN_TRACK_COORDS[(i + 1) % MAIN_TRACK_LENGTH]
        dx = abs(a[0] - b[0])
        dy = abs(a[1] - b[1])
        manhattan = dx + dy
        assert manhattan in (1, 2), f"cells {a} and {b} are not within one step"
        if manhattan == 2:
            assert dx == 1 and dy == 1, f"cells {a} and {b} aren't a diagonal step"
            diagonal_count += 1
    # Standard Ludo cross path has exactly 4 diagonal corner transitions.
    assert diagonal_count == 4


def test_home_column_coords() -> None:
    for color, cells in HOME_COLUMN_COORDS.items():
        assert len(cells) == HOME_COLUMN_SIZE - 1
        # Each home column must be a straight line.
        cols = {c for c, _ in cells}
        rows = {r for _, r in cells}
        assert len(cols) == 1 or len(rows) == 1
        _ = color


def test_yard_slots_are_inside_yard() -> None:
    yard_bounds = {
        Color.RED: (0, 5, 0, 5),
        Color.GREEN: (9, 14, 0, 5),
        Color.YELLOW: (9, 14, 9, 14),
        Color.BLUE: (0, 5, 9, 14),
    }
    for color, slots in YARD_SLOT_COORDS.items():
        c0, c1, r0, r1 = yard_bounds[color]
        for col, row in slots:
            assert c0 <= col <= c1
            assert r0 <= row <= r1


def test_token_grid_position_yard() -> None:
    t = Token(color=Color.RED, token_index=0)
    assert token_grid_position(t) == YARD_SLOT_COORDS[Color.RED][0]


def test_token_grid_position_track() -> None:
    t = Token(color=Color.RED, token_index=0, steps_from_start=0)
    assert token_grid_position(t) == MAIN_TRACK_COORDS[0]
    t = Token(color=Color.GREEN, token_index=0, steps_from_start=0)
    assert token_grid_position(t) == MAIN_TRACK_COORDS[13]


def test_token_grid_position_home_column() -> None:
    t = Token(color=Color.RED, token_index=0, steps_from_start=MAIN_TRACK_LENGTH + 0)
    assert token_grid_position(t) == HOME_COLUMN_COORDS[Color.RED][0]


def test_token_grid_position_finished() -> None:
    t = Token(
        color=Color.RED,
        token_index=0,
        steps_from_start=MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1,
    )
    assert token_grid_position(t) == (7, 7)


def test_grid_to_pixel_is_centered() -> None:
    x, y = grid_to_pixel(0, 0, origin_x=10, origin_y=10)
    assert (x, y) == (10 + 20, 10 + 20)

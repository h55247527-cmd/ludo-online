"""Tests for board geometry."""

from __future__ import annotations

import pytest

from ludo_rules.board import (
    HOME_COLUMN_SIZE,
    MAIN_TRACK_LENGTH,
    SAFE_SQUARES,
    absolute_track_position,
    color_entry_square,
    color_start_square,
    is_safe_square,
)
from ludo_rules.types import Color


def test_main_track_is_52_squares() -> None:
    assert MAIN_TRACK_LENGTH == 52


def test_home_column_size_is_5() -> None:
    assert HOME_COLUMN_SIZE == 5


def test_color_starts_are_evenly_spaced() -> None:
    starts = [color_start_square(c) for c in Color]
    assert starts == [0, 13, 26, 39]


def test_each_entry_is_one_before_start() -> None:
    for color in Color:
        assert color_entry_square(color) == (color_start_square(color) - 1) % MAIN_TRACK_LENGTH


def test_safe_squares_include_color_starts() -> None:
    for color in Color:
        assert color_start_square(color) in SAFE_SQUARES


def test_is_safe_square() -> None:
    assert is_safe_square(0)
    assert is_safe_square(8)
    assert not is_safe_square(1)
    assert not is_safe_square(50)


def test_absolute_track_position_red_is_identity() -> None:
    for steps in range(MAIN_TRACK_LENGTH):
        assert absolute_track_position(Color.RED, steps) == steps


def test_absolute_track_position_green_offset_by_13() -> None:
    assert absolute_track_position(Color.GREEN, 0) == 13
    assert absolute_track_position(Color.GREEN, 5) == 18
    # Wraps around past 51.
    assert absolute_track_position(Color.GREEN, 40) == (13 + 40) % MAIN_TRACK_LENGTH


def test_absolute_track_position_rejects_out_of_range() -> None:
    with pytest.raises(ValueError):
        absolute_track_position(Color.RED, MAIN_TRACK_LENGTH)
    with pytest.raises(ValueError):
        absolute_track_position(Color.RED, -1)

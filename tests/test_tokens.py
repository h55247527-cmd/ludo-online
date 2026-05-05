"""Tests for token location/state transitions."""

from __future__ import annotations

from ludo_rules.board import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH
from ludo_rules.state import Token
from ludo_rules.types import Color, TokenLocation


def test_new_token_starts_in_yard() -> None:
    t = Token(color=Color.RED, token_index=0)
    assert t.location is TokenLocation.YARD
    assert t.absolute_track_position is None


def test_token_on_start_is_on_track() -> None:
    t = Token(color=Color.RED, token_index=0, steps_from_start=0)
    assert t.location is TokenLocation.TRACK
    assert t.absolute_track_position == 0


def test_token_far_around_track_wraps() -> None:
    t = Token(color=Color.GREEN, token_index=0, steps_from_start=40)
    assert t.location is TokenLocation.TRACK
    assert t.absolute_track_position == (13 + 40) % MAIN_TRACK_LENGTH


def test_token_in_home_column() -> None:
    t = Token(
        color=Color.RED, token_index=0, steps_from_start=MAIN_TRACK_LENGTH + 1
    )
    assert t.location is TokenLocation.HOME_COLUMN
    assert t.home_column_index == 1


def test_token_finished_at_end() -> None:
    t = Token(
        color=Color.RED,
        token_index=0,
        steps_from_start=MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1,
    )
    assert t.location is TokenLocation.FINISHED
    assert t.is_finished()


def test_send_to_yard_resets_state() -> None:
    t = Token(color=Color.RED, token_index=0, steps_from_start=12, shielded_until_turn=99)
    t.send_to_yard()
    assert t.location is TokenLocation.YARD
    assert t.shielded_until_turn == -1

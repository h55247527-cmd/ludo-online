"""Tests for the time-based animation helpers."""

from __future__ import annotations

from client.animation import (
    CaptureFlashAnimation,
    DiceRollAnimation,
    TokenMoveAnimation,
)
from ludo_rules import Color


def test_dice_settles_on_final_after_duration() -> None:
    anim = DiceRollAnimation(final=4, duration_ms=500.0, started_at_ms=1000.0)
    assert anim.value_at(2000.0) == 4
    assert anim.is_done(2000.0)


def test_dice_returns_in_range_during_roll() -> None:
    anim = DiceRollAnimation(final=6, duration_ms=500.0, started_at_ms=0.0)
    samples = [anim.value_at(t) for t in range(0, 400, 30)]
    assert all(1 <= v <= 6 for v in samples)


def test_dice_zero_duration_is_immediate() -> None:
    anim = DiceRollAnimation(final=3, duration_ms=0.0)
    assert anim.value_at(0.0) == 3
    assert anim.is_done(0.0)


def test_token_move_eases_from_to() -> None:
    anim = TokenMoveAnimation(
        color=Color.RED,
        token_index=0,
        from_cell=(0, 0),
        to_cell=(10, 0),
        duration_ms=400.0,
        started_at_ms=0.0,
    )
    start = anim.position_at(0.0)
    mid = anim.position_at(200.0)
    end = anim.position_at(400.0)
    assert start == (0.0, 0.0)
    assert end == (10.0, 0.0)
    # mid should be progressed but not exactly halfway because of easing
    assert 0.0 < mid[0] < 10.0
    assert mid[1] == 0.0
    assert anim.is_done(400.0)


def test_token_move_clamps_progress() -> None:
    anim = TokenMoveAnimation(
        color=Color.GREEN,
        token_index=2,
        from_cell=(1, 1),
        to_cell=(2, 2),
        duration_ms=200.0,
        started_at_ms=0.0,
    )
    # Past completion still returns the final cell.
    assert anim.position_at(1000.0) == (2.0, 2.0)


def test_capture_flash_alpha_curve() -> None:
    flash = CaptureFlashAnimation(cell=(7, 7), duration_ms=400.0, started_at_ms=0.0)
    assert flash.alpha_at(0.0) == 0.0  # sin(0) == 0
    mid = flash.alpha_at(200.0)
    assert 0.9 <= mid <= 1.0  # peak around halfway
    assert flash.alpha_at(400.0) <= 1e-9
    assert flash.is_done(400.0)

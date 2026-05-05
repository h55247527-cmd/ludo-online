"""Engine tests for Quick mode."""

from __future__ import annotations

from ludo_rules import (
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)


def test_quick_any_roll_releases_yard_token(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.QUICK, four_ffa_players)
    engine.roll_dice(state, forced=2)
    moves = engine.legal_moves(state, 2)
    leave_moves = [m for m in moves if m.leaves_yard]
    assert len(leave_moves) == 4
    # Roll of 2 in Quick: token leaves yard AND advances by (dice-1) extra steps.
    assert all(m.new_steps_from_start == 1 for m in leave_moves)


def test_quick_six_still_grants_extra_turn(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.QUICK, four_ffa_players)
    engine.roll_dice(state, forced=6)
    moves = engine.legal_moves(state, 6)
    result = engine.apply_move(state, moves[0])
    assert result.grants_extra_turn


def test_quick_non_six_does_not_grant_extra(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.QUICK, four_ffa_players)
    engine.roll_dice(state, forced=3)
    moves = engine.legal_moves(state, 3)
    result = engine.apply_move(state, moves[0])
    assert result.grants_extra_turn is False

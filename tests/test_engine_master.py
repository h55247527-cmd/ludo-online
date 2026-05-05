"""Engine tests for Master mode."""

from __future__ import annotations

from ludo_rules import (
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
    Winner,
)


def test_master_any_roll_releases_token(
    engine: LudoEngine, one_v_one_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.MASTER, one_v_one_players)
    engine.roll_dice(state, forced=4)
    moves = engine.legal_moves(state, 4)
    leave = [m for m in moves if m.leaves_yard]
    assert len(leave) == 4


def test_master_capturing_all_wins(
    engine: LudoEngine, one_v_one_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.MASTER, one_v_one_players)
    state.players[0].captures = 4  # Captured every GREEN token.
    # Trigger determine_winner via apply_move; do a no-op move (move yard token out).
    engine.roll_dice(state, forced=6)
    moves = engine.legal_moves(state, 6)
    result = engine.apply_move(state, moves[0])
    assert result.game_over
    assert result.winner is Winner.RED


def test_master_loses_classic_win_path(
    engine: LudoEngine, one_v_one_players: list[Player]
) -> None:
    """Master also accepts the classic 'finish all tokens' win as a fallback."""
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.MASTER, one_v_one_players)
    from ludo_rules.board import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH

    finish_pos = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1
    for tok in state.players[0].tokens[:3]:
        tok.steps_from_start = finish_pos
    state.players[0].tokens[3].steps_from_start = finish_pos - 1
    engine.roll_dice(state, forced=1)
    moves = engine.legal_moves(state, 1)
    finishing = next(m for m in moves if m.token_index == 3)
    result = engine.apply_move(state, finishing)
    assert result.winner is Winner.RED

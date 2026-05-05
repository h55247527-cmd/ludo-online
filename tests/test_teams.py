"""Tests for 2v2 team behaviour."""

from __future__ import annotations

from ludo_rules import (
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
    Winner,
)
from ludo_rules.board import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH


def test_2v2_does_not_capture_teammate(
    engine: LudoEngine, two_v_two_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.TWO_V_TWO, GameMode.CLASSIC, two_v_two_players)
    # Teams: RED + YELLOW (team 0), GREEN + BLUE (team 1).
    # Place YELLOW token on absolute square 5; YELLOW start = 26 → steps = (5-26) % 52 = 31.
    yellow_token = state.players[2].tokens[0]
    yellow_token.steps_from_start = 31
    assert yellow_token.absolute_track_position == 5

    red_token = state.players[0].tokens[0]
    red_token.steps_from_start = 0
    engine.roll_dice(state, forced=5)
    moves = engine.legal_moves(state, 5)
    red_move = next(m for m in moves if m.token_index == 0)
    assert red_move.is_capture is False


def test_2v2_team_finishes_to_win(
    engine: LudoEngine, two_v_two_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.TWO_V_TWO, GameMode.CLASSIC, two_v_two_players)
    finish = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1
    # RED: 4 finished. YELLOW: 3 finished + 1 about to finish.
    for tok in state.players[0].tokens:
        tok.steps_from_start = finish
    for tok in state.players[2].tokens[:3]:
        tok.steps_from_start = finish
    state.players[2].tokens[3].steps_from_start = finish - 2
    state.current_player_index = 2  # YELLOW's turn
    engine.roll_dice(state, forced=2)
    moves = engine.legal_moves(state, 2)
    finishing = next(m for m in moves if m.token_index == 3)
    result = engine.apply_move(state, finishing)
    assert result.game_over
    assert result.winner is Winner.TEAM_A

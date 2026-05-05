"""Engine tests for Classic mode."""

from __future__ import annotations

from ludo_rules import (
    Color,
    GameMode,
    GameState,
    LudoEngine,
    Player,
    PlayerSetup,
    TokenLocation,
    Winner,
)
from ludo_rules.board import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH


def test_classic_yard_token_needs_six(engine: LudoEngine, classic_4ffa: GameState) -> None:
    engine.roll_dice(classic_4ffa, forced=3)
    assert engine.legal_moves(classic_4ffa, 3) == []


def test_classic_six_releases_yard_token(engine: LudoEngine, classic_4ffa: GameState) -> None:
    engine.roll_dice(classic_4ffa, forced=6)
    moves = engine.legal_moves(classic_4ffa, 6)
    assert len(moves) == 4
    for move in moves:
        assert move.leaves_yard
        assert move.new_steps_from_start == 0


def test_classic_six_grants_extra_turn(engine: LudoEngine, classic_4ffa: GameState) -> None:
    engine.roll_dice(classic_4ffa, forced=6)
    moves = engine.legal_moves(classic_4ffa, 6)
    result = engine.apply_move(classic_4ffa, moves[0])
    assert result.grants_extra_turn
    engine.end_turn(classic_4ffa, grants_extra=result.grants_extra_turn)
    assert classic_4ffa.current_player.color is Color.RED


def test_classic_non_six_advances_to_next_player(
    engine: LudoEngine, classic_4ffa: GameState
) -> None:
    # First player is RED; rolls 3 → no legal moves → turn advances.
    engine.roll_dice(classic_4ffa, forced=3)
    moves = engine.legal_moves(classic_4ffa, 3)
    assert moves == []
    engine.end_turn(classic_4ffa, grants_extra=False)
    assert classic_4ffa.current_player.color is Color.GREEN


def test_classic_three_sixes_forfeits_turn(
    engine: LudoEngine, classic_4ffa: GameState
) -> None:
    # Simulate: place a token on track, then roll three 6s in succession.
    classic_4ffa.players[0].tokens[0].steps_from_start = 5
    engine.roll_dice(classic_4ffa, forced=6)
    engine.roll_dice(classic_4ffa, forced=6)
    engine.roll_dice(classic_4ffa, forced=6)
    assert engine.legal_moves(classic_4ffa, 6) == []


def test_classic_capture_sends_opponent_home(
    engine: LudoEngine, classic_4ffa: GameState
) -> None:
    # Put GREEN token at absolute square 5 (steps 44 for GREEN, since (13+44)%52=5).
    green_token = classic_4ffa.players[1].tokens[0]
    green_token.steps_from_start = 44
    assert green_token.absolute_track_position == 5

    # RED is at start (square 0). Roll a 5 → lands on square 5 → captures.
    red_token = classic_4ffa.players[0].tokens[0]
    red_token.steps_from_start = 0
    engine.roll_dice(classic_4ffa, forced=5)
    moves = engine.legal_moves(classic_4ffa, 5)
    capture_moves = [m for m in moves if m.is_capture]
    assert len(capture_moves) == 1
    capture = capture_moves[0]
    assert capture.captured_color is Color.GREEN

    result = engine.apply_move(classic_4ffa, capture)
    assert result.captured == [(Color.GREEN, 0)]
    assert green_token.location is TokenLocation.YARD


def test_classic_safe_square_blocks_capture(
    engine: LudoEngine, classic_4ffa: GameState
) -> None:
    # Put GREEN token on square 8 (a star/safe square).
    green_token = classic_4ffa.players[1].tokens[0]
    # GREEN steps to land on absolute 8: (13 + s) % 52 == 8 → s == 47.
    green_token.steps_from_start = 47
    assert green_token.absolute_track_position == 8

    # RED at square 3, rolls 5 → lands on safe square 8 → no capture.
    red_token = classic_4ffa.players[0].tokens[0]
    red_token.steps_from_start = 3
    engine.roll_dice(classic_4ffa, forced=5)
    moves = engine.legal_moves(classic_4ffa, 5)
    matching = [m for m in moves if m.token_index == 0]
    assert len(matching) == 1
    assert matching[0].is_capture is False


def test_classic_overshoot_invalid(engine: LudoEngine, classic_4ffa: GameState) -> None:
    red_token = classic_4ffa.players[0].tokens[0]
    # Place 1 step short of finish: steps == TOTAL - 2.
    red_token.steps_from_start = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 2
    engine.roll_dice(classic_4ffa, forced=4)
    moves = engine.legal_moves(classic_4ffa, 4)
    # Must roll exactly 1 to finish; rolling 4 cannot move this token.
    assert all(m.token_index != 0 for m in moves)


def test_classic_exact_roll_finishes(engine: LudoEngine, classic_4ffa: GameState) -> None:
    red_token = classic_4ffa.players[0].tokens[0]
    red_token.steps_from_start = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 2
    engine.roll_dice(classic_4ffa, forced=1)
    moves = engine.legal_moves(classic_4ffa, 1)
    finishing = [m for m in moves if m.token_index == 0]
    assert len(finishing) == 1
    assert finishing[0].is_finishing
    result = engine.apply_move(classic_4ffa, finishing[0])
    assert result.finished_token
    assert red_token.is_finished()


def test_classic_all_finished_wins(engine: LudoEngine, classic_4ffa: GameState) -> None:
    red = classic_4ffa.players[0]
    finish_pos = MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1
    for tok in red.tokens[:3]:
        tok.steps_from_start = finish_pos
    # Final token: 1 step away from finish.
    red.tokens[3].steps_from_start = finish_pos - 1

    engine.roll_dice(classic_4ffa, forced=1)
    moves = engine.legal_moves(classic_4ffa, 1)
    finishing = next(m for m in moves if m.token_index == 3)
    result = engine.apply_move(classic_4ffa, finishing)
    assert result.game_over
    assert result.winner is Winner.RED
    assert classic_4ffa.is_game_over()


def test_capture_grants_extra_turn(engine: LudoEngine, classic_4ffa: GameState) -> None:
    # Like test_classic_capture_sends_opponent_home, but verify extra turn.
    classic_4ffa.players[1].tokens[0].steps_from_start = 44  # GREEN at abs square 5
    classic_4ffa.players[0].tokens[0].steps_from_start = 0
    engine.roll_dice(classic_4ffa, forced=5)
    moves = engine.legal_moves(classic_4ffa, 5)
    capture = next(m for m in moves if m.is_capture)
    result = engine.apply_move(classic_4ffa, capture)
    assert result.grants_extra_turn


def assert_seat_order(state: GameState, expected: list[Color]) -> None:
    assert [p.color for p in state.players] == expected


def test_seating_order(engine: LudoEngine, four_ffa_players: list[Player]) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.CLASSIC, four_ffa_players)
    assert_seat_order(state, [Color.RED, Color.GREEN, Color.YELLOW, Color.BLUE])

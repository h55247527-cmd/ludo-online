"""Engine tests for Magic mode."""

from __future__ import annotations

import random

from ludo_rules import (
    GameMode,
    LudoEngine,
    MagicEffect,
    Player,
    PlayerSetup,
    TokenLocation,
)
from ludo_rules.board import MAIN_TRACK_LENGTH
from ludo_rules.modes.magic import random_magic_layout


def test_magic_layout_avoids_safe_squares() -> None:
    layout = random_magic_layout(rng=random.Random(0), count=20)
    from ludo_rules.board import SAFE_SQUARES

    for pos in layout:
        assert pos not in SAFE_SQUARES
        assert 0 <= pos < MAIN_TRACK_LENGTH


def test_magic_send_home_effect_returns_token_to_yard(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.MAGIC, four_ffa_players)
    # Override the magic layout to put SEND_HOME on absolute square 3.
    state.magic_squares = {3: MagicEffect.SEND_HOME.value}

    red_token = state.players[0].tokens[0]
    red_token.steps_from_start = 0
    engine.roll_dice(state, forced=3)
    moves = engine.legal_moves(state, 3)
    move = next(m for m in moves if m.token_index == 0)
    result = engine.apply_move(state, move)
    assert result.triggered_magic is MagicEffect.SEND_HOME
    assert red_token.location is TokenLocation.YARD


def test_magic_double_roll_grants_extra_turn(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.MAGIC, four_ffa_players)
    state.magic_squares = {3: MagicEffect.DOUBLE_ROLL.value}
    state.players[0].tokens[0].steps_from_start = 0
    engine.roll_dice(state, forced=3)
    moves = engine.legal_moves(state, 3)
    move = next(m for m in moves if m.token_index == 0)
    result = engine.apply_move(state, move)
    assert result.triggered_magic is MagicEffect.DOUBLE_ROLL
    assert result.grants_extra_turn


def test_magic_teleport_advances_token(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.MAGIC, four_ffa_players)
    state.magic_squares = {3: MagicEffect.TELEPORT_FORWARD.value}
    red_token = state.players[0].tokens[0]
    red_token.steps_from_start = 0
    engine.roll_dice(state, forced=3)
    moves = engine.legal_moves(state, 3)
    move = next(m for m in moves if m.token_index == 0)
    result = engine.apply_move(state, move)
    assert result.triggered_magic is MagicEffect.TELEPORT_FORWARD
    # 3 normal steps + 6 teleport = 9 total.
    assert red_token.steps_from_start == 9
    assert result.magic_extra_steps == 6


def test_magic_shield_protects_from_capture(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.MAGIC, four_ffa_players)
    # GREEN lands on a SHIELD tile at absolute square 5.
    state.magic_squares = {5: MagicEffect.SHIELD.value}

    green_token = state.players[1].tokens[0]
    green_token.steps_from_start = 43  # GREEN at abs 4
    state.current_player_index = 1
    engine.roll_dice(state, forced=1)
    moves = engine.legal_moves(state, 1)
    move = next(m for m in moves if m.token_index == 0)
    result = engine.apply_move(state, move)
    assert result.triggered_magic is MagicEffect.SHIELD
    assert green_token.shielded_until_turn > state.turn_number
    engine.end_turn(state, grants_extra=result.grants_extra_turn)

    # Now RED tries to capture GREEN at square 5.
    red_token = state.players[0].tokens[0]
    red_token.steps_from_start = 0
    state.current_player_index = 0
    engine.roll_dice(state, forced=5)
    moves = engine.legal_moves(state, 5)
    red_move = next(m for m in moves if m.token_index == 0)
    # Should NOT be a capture because GREEN is shielded.
    assert red_move.is_capture is False

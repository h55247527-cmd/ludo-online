"""Tests for the greedy AI."""

from __future__ import annotations

import random

from ludo_rules import (
    Color,
    GameMode,
    GameState,
    GreedyAI,
    LudoEngine,
    PlayerSetup,
)


def test_greedy_prefers_capture(engine: LudoEngine, classic_4ffa: GameState) -> None:
    # Place GREEN at abs 5; RED at start can capture if rolls 5.
    classic_4ffa.players[1].tokens[0].steps_from_start = 44
    classic_4ffa.players[0].tokens[0].steps_from_start = 0
    classic_4ffa.players[0].tokens[1].steps_from_start = 10  # Another option, no capture.
    engine.roll_dice(classic_4ffa, forced=5)
    moves = engine.legal_moves(classic_4ffa, 5)
    ai = GreedyAI(rng=random.Random(0))
    chosen = ai.choose(classic_4ffa, moves)
    assert chosen is not None
    assert chosen.is_capture
    assert chosen.captured_color is Color.GREEN


def test_greedy_returns_none_for_no_moves(engine: LudoEngine, classic_4ffa: GameState) -> None:
    engine.roll_dice(classic_4ffa, forced=3)  # Yard tokens cannot leave on a 3.
    moves = engine.legal_moves(classic_4ffa, 3)
    ai = GreedyAI(rng=random.Random(0))
    assert ai.choose(classic_4ffa, moves) is None


def test_greedy_completes_a_full_classic_game(engine: LudoEngine) -> None:
    """End-to-end smoke test: AI vs AI Classic 1v1 must finish in finite turns."""
    from tests.conftest import make_player

    players = [make_player(Color.RED, is_ai=True), make_player(Color.GREEN, is_ai=True)]
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.CLASSIC, players)
    ai = GreedyAI(rng=random.Random(123))

    for _ in range(5_000):
        if state.is_game_over():
            break
        roll = engine.roll_dice(state)
        moves = engine.legal_moves(state, roll)
        chosen = ai.choose(state, moves)
        if chosen is None:
            engine.end_turn(state, grants_extra=False)
            continue
        result = engine.apply_move(state, chosen)
        engine.end_turn(state, grants_extra=result.grants_extra_turn)
    assert state.is_game_over(), "AI vs AI game should finish within 5000 turns"

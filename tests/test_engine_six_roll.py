"""Engine tests for 6-Roll mode."""

from __future__ import annotations

from ludo_rules import (
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)


def test_six_roll_only_six_moves(engine: LudoEngine, four_ffa_players: list[Player]) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.SIX_ROLL, four_ffa_players)
    for d in range(1, 6):
        engine.roll_dice(state, forced=d)
        assert engine.legal_moves(state, d) == []


def test_six_roll_six_releases_token(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.SIX_ROLL, four_ffa_players)
    engine.roll_dice(state, forced=6)
    moves = engine.legal_moves(state, 6)
    assert len(moves) == 4
    assert all(m.leaves_yard for m in moves)


def test_six_roll_unlimited_sixes(
    engine: LudoEngine, four_ffa_players: list[Player]
) -> None:
    """6-Roll mode does not penalise three sixes in a row."""
    state = engine.new_game(PlayerSetup.FOUR_FFA, GameMode.SIX_ROLL, four_ffa_players)
    state.players[0].tokens[0].steps_from_start = 5
    for _ in range(5):
        engine.roll_dice(state, forced=6)
        moves = engine.legal_moves(state, 6)
        assert moves != []

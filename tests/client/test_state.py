"""Tests for client-side state rehydration from JSON payloads."""

from __future__ import annotations

from client.state import move_from_payload, state_from_payload
from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
    Winner,
)
from server.views import move_view, state_view


def _new_state(setup: PlayerSetup = PlayerSetup.ONE_V_ONE):
    engine = LudoEngine()
    players = [
        Player(color=Color.RED, name="A"),
        Player(color=Color.GREEN, name="B"),
    ]
    return engine.new_game(setup, GameMode.CLASSIC, players)


def test_state_roundtrip() -> None:
    state = _new_state()
    state.players[0].tokens[0].steps_from_start = 5
    payload = state_view(state).model_dump(mode="json")
    rehydrated = state_from_payload(payload)
    assert rehydrated.setup is state.setup
    assert rehydrated.mode is state.mode
    assert rehydrated.current_player.color is state.current_player.color
    assert rehydrated.players[0].tokens[0].steps_from_start == 5


def test_move_roundtrip() -> None:
    engine = LudoEngine()
    state = _new_state()
    engine.roll_dice(state, forced=6)
    moves = engine.legal_moves(state, 6)
    payload = move_view(moves[0]).model_dump(mode="json")
    rehydrated = move_from_payload(payload)
    assert rehydrated.color is moves[0].color
    assert rehydrated.token_index == moves[0].token_index
    assert rehydrated.is_capture == moves[0].is_capture


def test_winner_round_trip() -> None:
    state = _new_state()
    state.winner = Winner.RED
    payload = state_view(state).model_dump(mode="json")
    rehydrated = state_from_payload(payload)
    assert rehydrated.winner is Winner.RED

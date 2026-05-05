"""Tests for protocol parsing and view conversion."""

from __future__ import annotations

import pytest
from pydantic import ValidationError

from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)
from server.protocol import (
    ChatMessage,
    JoinMessage,
    MoveMessage,
    RollDiceMessage,
    parse_client_message,
)
from server.views import state_view


def test_parse_join_message() -> None:
    msg = parse_client_message(
        {"type": "join", "name": "Hashir", "mode": "classic", "setup": "1v1"}
    )
    assert isinstance(msg, JoinMessage)
    assert msg.name == "Hashir"
    assert msg.mode is GameMode.CLASSIC
    assert msg.setup is PlayerSetup.ONE_V_ONE


def test_parse_join_with_room_code() -> None:
    msg = parse_client_message({"type": "join", "name": "X", "room_code": "ABC123"})
    assert isinstance(msg, JoinMessage)
    assert msg.room_code == "ABC123"


def test_parse_join_rejects_short_name() -> None:
    with pytest.raises(ValidationError):
        parse_client_message({"type": "join", "name": ""})


def test_parse_join_rejects_bad_room_code() -> None:
    with pytest.raises(ValidationError):
        parse_client_message({"type": "join", "name": "X", "room_code": "abc!"})


def test_parse_roll_dice() -> None:
    msg = parse_client_message({"type": "roll_dice"})
    assert isinstance(msg, RollDiceMessage)


def test_parse_move_validates_token_index() -> None:
    msg = parse_client_message({"type": "move", "token_index": 2})
    assert isinstance(msg, MoveMessage)
    with pytest.raises(ValidationError):
        parse_client_message({"type": "move", "token_index": 5})


def test_parse_chat_validates_text_length() -> None:
    msg = parse_client_message({"type": "chat", "text": "hi"})
    assert isinstance(msg, ChatMessage)
    with pytest.raises(ValidationError):
        parse_client_message({"type": "chat", "text": ""})


def test_parse_unknown_type_raises() -> None:
    with pytest.raises(ValidationError):
        parse_client_message({"type": "unknown"})


def test_state_view_serialises_cleanly() -> None:
    engine = LudoEngine()
    players = [
        Player(color=Color.RED, name="A"),
        Player(color=Color.GREEN, name="B"),
    ]
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.CLASSIC, players)
    view = state_view(state)
    payload = view.model_dump(mode="json")
    assert payload["mode"] == "classic"
    assert payload["setup"] == "1v1"
    assert payload["current_player"] == "red"
    assert len(payload["players"]) == 2
    assert payload["players"][0]["color"] == "red"

"""Test ``ClientGame.apply_message`` for all server→client message types."""

from __future__ import annotations

from client.game import ClientGame
from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)
from server.views import move_view, state_view


def _state_payload():
    engine = LudoEngine()
    players = [
        Player(color=Color.RED, name="A"),
        Player(color=Color.GREEN, name="B"),
    ]
    return state_view(
        engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.CLASSIC, players)
    ).model_dump(mode="json")


def test_apply_joined() -> None:
    g = ClientGame()
    g.apply_message(
        {
            "type": "joined",
            "room_code": "ABC123",
            "seat": "red",
            "state": _state_payload(),
        }
    )
    assert g.seat_color is Color.RED
    assert g.state is not None
    assert "Joined" in g.last_event


def test_apply_room_state_with_moves() -> None:
    g = ClientGame()
    engine = LudoEngine()
    players = [
        Player(color=Color.RED, name="A"),
        Player(color=Color.GREEN, name="B"),
    ]
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.CLASSIC, players)
    engine.roll_dice(state, forced=6)
    moves = engine.legal_moves(state, 6)
    g.apply_message(
        {
            "type": "room_state",
            "state": state_view(state).model_dump(mode="json"),
            "available_moves": [move_view(m).model_dump(mode="json") for m in moves],
        }
    )
    assert g.state is not None
    assert len(g.available_moves) == len(moves)


def test_apply_dice_rolled_updates_event() -> None:
    g = ClientGame()
    g.apply_message({"type": "dice_rolled", "by": "red", "value": 4})
    assert "rolled 4" in g.last_event


def test_apply_move_applied_with_capture() -> None:
    g = ClientGame()
    g.apply_message(
        {
            "type": "move_applied",
            "by": "red",
            "move": {
                "color": "red",
                "token_index": 0,
                "from_steps": 0,
                "new_steps_from_start": 5,
                "is_capture": True,
                "captured_color": "green",
                "captured_token_index": 0,
                "is_finishing": False,
                "leaves_yard": False,
            },
            "captured": [["green", 0]],
            "finished_token": False,
            "triggered_magic": None,
            "magic_extra_steps": 0,
        }
    )
    assert "capture" in g.last_event


def test_apply_chat_appends_to_log() -> None:
    g = ClientGame()
    for i in range(10):
        g.apply_message({"type": "chat", "sender": "red", "sender_name": "A", "text": f"hi-{i}"})
    assert len(g.chat_log) == 10
    assert g.chat_log[0] == ("A", "hi-0")
    assert g.chat_log[-1] == ("A", "hi-9")


def test_apply_chat_capped_at_200() -> None:
    g = ClientGame()
    for i in range(250):
        g.apply_message({"type": "chat", "sender": "red", "sender_name": "A", "text": f"hi-{i}"})
    assert len(g.chat_log) == 200
    assert g.chat_log[0] == ("A", "hi-50")
    assert g.chat_log[-1] == ("A", "hi-249")


def test_apply_error_records_error() -> None:
    g = ClientGame()
    g.apply_message({"type": "error", "code": "not_your_turn", "message": "Wait."})
    assert g.error is not None
    assert "not_your_turn" in g.error


def test_apply_game_over() -> None:
    g = ClientGame()
    g.apply_message({"type": "game_over", "winner": "red"})
    assert "Game over" in g.last_event


def test_apply_pong_is_noop() -> None:
    g = ClientGame()
    g.apply_message({"type": "pong"})
    assert g.error is None

"""Integration tests for the FastAPI websocket app."""

from __future__ import annotations

from fastapi.testclient import TestClient

from server.app import create_app


def test_health_endpoint() -> None:
    client = TestClient(create_app())
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_rooms_endpoint_starts_empty() -> None:
    client = TestClient(create_app())
    r = client.get("/rooms")
    assert r.status_code == 200
    assert r.json() == {"rooms": []}


def test_websocket_join_creates_room() -> None:
    app = create_app()
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "join", "name": "Alice", "setup": "1v1", "mode": "classic"})
        joined = ws.receive_json()
        assert joined["type"] == "joined"
        assert joined["seat"] == "red"
        assert joined["state"]["mode"] == "classic"
        # Initial room_state push should follow.
        room_state = ws.receive_json()
        assert room_state["type"] == "room_state"


def test_websocket_two_clients_play_a_dice_roll() -> None:
    app = create_app()
    client = TestClient(app)
    with (
        client.websocket_connect("/ws") as ws_a,
        client.websocket_connect("/ws") as ws_b,
    ):
        ws_a.send_json({"type": "join", "name": "Alice", "setup": "1v1", "mode": "classic"})
        joined_a = ws_a.receive_json()
        assert joined_a["seat"] == "red"
        room_code = joined_a["room_code"]
        # Initial state push for ws_a.
        ws_a.receive_json()

        ws_b.send_json(
            {
                "type": "join",
                "name": "Bob",
                "setup": "1v1",
                "mode": "classic",
                "room_code": room_code,
            }
        )
        joined_b = ws_b.receive_json()
        assert joined_b["seat"] == "green"
        # Each side gets a fresh state push.
        ws_b.receive_json()
        ws_a.receive_json()  # state push for ws_a after ws_b joined

        # RED rolls.
        ws_a.send_json({"type": "roll_dice"})
        # Both should see dice_rolled.
        evt_a = ws_a.receive_json()
        evt_b = ws_b.receive_json()
        assert evt_a["type"] == "dice_rolled"
        assert evt_b["type"] == "dice_rolled"
        assert evt_a["by"] == "red"
        assert evt_a["value"] == evt_b["value"]


def test_websocket_ping_returns_pong() -> None:
    app = create_app()
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "ping"})
        pong = ws.receive_json()
        assert pong["type"] == "pong"


def test_websocket_invalid_message_returns_error() -> None:
    app = create_app()
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "totally_unknown"})
        err = ws.receive_json()
        assert err["type"] == "error"
        assert err["code"] == "invalid_message"


def test_websocket_join_with_unknown_room_code() -> None:
    app = create_app()
    client = TestClient(app)
    with client.websocket_connect("/ws") as ws:
        ws.send_json({"type": "join", "name": "Solo", "room_code": "ZZZZZZ"})
        err = ws.receive_json()
        assert err["type"] == "error"
        assert err["code"] == "no_such_room"

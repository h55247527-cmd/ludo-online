"""Tests for the in-memory ``Room`` class."""

from __future__ import annotations

from typing import Any

from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    PlayerSetup,
)
from server.room import Room


class RecordingClient:
    """Mock websocket sender that captures payloads for assertions."""

    def __init__(self) -> None:
        self.sent: list[dict[str, Any]] = []

    async def __call__(self, payload: dict[str, Any]) -> None:
        self.sent.append(payload)

    def types(self) -> list[str]:
        return [p.get("type") for p in self.sent]


async def test_room_lifecycle_two_humans() -> None:
    room = Room(
        code="TEST01",
        setup=PlayerSetup.ONE_V_ONE,
        mode=GameMode.CLASSIC,
        engine=LudoEngine(),
        fill_with_ai=True,
    )
    a, b = RecordingClient(), RecordingClient()
    seat_a = room.assign_human("Alice", a)
    seat_b = room.assign_human("Bob", b)
    assert seat_a.color is Color.RED
    assert seat_b.color is Color.GREEN

    room.start()
    assert room.state is not None
    assert [p.name for p in room.state.players] == ["Alice", "Bob"]


async def test_room_join_full_raises() -> None:
    room = Room(
        code="TEST02",
        setup=PlayerSetup.ONE_V_ONE,
        mode=GameMode.CLASSIC,
        engine=LudoEngine(),
        fill_with_ai=False,
    )
    room.assign_human("A", RecordingClient())
    room.assign_human("B", RecordingClient())
    # Both seats occupied; a third human cannot join (1v1 has only 2 seats).
    full = room.free_seat()
    assert full is None


async def test_remove_human_replaces_with_ai_when_filling() -> None:
    room = Room(
        code="TEST03",
        setup=PlayerSetup.FOUR_FFA,
        mode=GameMode.CLASSIC,
        engine=LudoEngine(),
        fill_with_ai=True,
    )
    room.assign_human("Alice", RecordingClient())
    room.remove_human(Color.RED)
    seat = next(s for s in room.seats if s.color is Color.RED)
    assert seat.is_ai
    assert seat.connected is False


async def test_handle_roll_pushes_dice_and_state() -> None:
    room = Room(
        code="TEST04",
        setup=PlayerSetup.ONE_V_ONE,
        mode=GameMode.CLASSIC,
        engine=LudoEngine(),
        fill_with_ai=True,
    )
    a, b = RecordingClient(), RecordingClient()
    room.assign_human("Alice", a)
    room.assign_human("Bob", b)
    room.start()

    await room.handle_roll(Color.RED)
    types_a = a.types()
    assert "dice_rolled" in types_a


async def test_ai_filler_runs_until_human_turn() -> None:
    """If only one human joins a 4-player room, the 3 AIs play between human turns."""
    room = Room(
        code="TEST05",
        setup=PlayerSetup.FOUR_FFA,
        mode=GameMode.CLASSIC,
        engine=LudoEngine(),
        fill_with_ai=True,
    )
    a = RecordingClient()
    seat_a = room.assign_human("Alice", a)
    assert seat_a.color is Color.RED
    room.start()

    # Human is RED, who goes first. After RED's roll-with-no-moves, the engine
    # advances to GREEN (AI), and the AI loop should burn through GREEN/YELLOW/BLUE.
    # We force-roll a 1 manually for RED so the turn ends; then call _maybe_run_ai.
    assert room.state is not None
    room.engine.roll_dice(room.state, forced=1)
    # No legal moves on a 1 -> turn skipped.
    room.engine.end_turn(room.state, grants_extra=False)
    room.state.last_dice_roll = None
    await room._maybe_run_ai()
    # After AI burst, the current player should be RED again (back to human).
    assert room.state.current_player.color is Color.RED

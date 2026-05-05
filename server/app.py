"""FastAPI + WebSocket entrypoint for the ludo-online server."""

from __future__ import annotations

import logging
from typing import Any

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from pydantic import ValidationError

from server.manager import RoomManager
from server.protocol import (
    ChatMessage,
    ErrorMessage,
    JoinMessage,
    LeaveMessage,
    MoveMessage,
    PingMessage,
    PongMessage,
    RollDiceMessage,
    parse_client_message,
)
from server.room import Room

logger = logging.getLogger(__name__)


def create_app(manager: RoomManager | None = None) -> FastAPI:
    """Build a fresh FastAPI app, optionally reusing an existing ``RoomManager``."""
    app = FastAPI(title="ludo-online server", version="0.1.0")
    mgr = manager or RoomManager()
    app.state.room_manager = mgr

    @app.get("/health")
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    @app.get("/rooms")
    async def list_rooms() -> dict[str, Any]:
        return {
            "rooms": [
                {
                    "code": r.code,
                    "setup": r.setup.value,
                    "mode": r.mode.value,
                    "started": r.started,
                    "human_count": len(r.occupied_human_seats()),
                    "seats": len(r.seats),
                }
                for r in mgr.all_rooms()
                if not r.closed
            ]
        }

    @app.websocket("/ws")
    async def ws_endpoint(websocket: WebSocket) -> None:
        await websocket.accept()
        room: Room | None = None
        seat_color = None

        async def send_one(payload: dict[str, Any]) -> None:
            try:
                await websocket.send_json(payload)
            except Exception as exc:  # noqa: BLE001 -- WebSocket can fail in many ways
                logger.debug("send failed: %s", exc)

        try:
            while True:
                raw = await websocket.receive_json()
                try:
                    msg = parse_client_message(raw)
                except ValidationError as exc:
                    await send_one(
                        ErrorMessage(code="invalid_message", message=str(exc)).model_dump(mode="json")
                    )
                    continue

                if isinstance(msg, JoinMessage):
                    if room is not None:
                        await send_one(
                            ErrorMessage(
                                code="already_joined", message="Leave first to join another room."
                            ).model_dump(mode="json")
                        )
                        continue
                    if msg.room_code:
                        candidate = mgr.get(msg.room_code)
                        if candidate is None:
                            await send_one(
                                ErrorMessage(
                                    code="no_such_room", message="Room code not found."
                                ).model_dump(mode="json")
                            )
                            continue
                        room = candidate
                    else:
                        room = await mgr.find_or_create(msg.setup, msg.mode, msg.fill_with_ai)
                    if room.free_seat() is None:
                        await send_one(
                            ErrorMessage(
                                code="room_full", message="That room is full."
                            ).model_dump(mode="json")
                        )
                        room = None
                        continue
                    seat = room.assign_human(msg.name, send_one)
                    seat_color = seat.color
                    if not room.started:
                        room.start()
                    await room.send_joined(seat_color)
                    await room.push_state_to_all()
                    await room._maybe_run_ai()  # If AI is first, kick it off.

                elif isinstance(msg, LeaveMessage):
                    if room is not None and seat_color is not None:
                        room.remove_human(seat_color)
                        await room.push_state_to_all()
                    room = None
                    seat_color = None

                elif isinstance(msg, RollDiceMessage):
                    if room is None or seat_color is None:
                        await send_one(
                            ErrorMessage(
                                code="not_in_room", message="Join a room first."
                            ).model_dump(mode="json")
                        )
                        continue
                    await room.handle_roll(seat_color)

                elif isinstance(msg, MoveMessage):
                    if room is None or seat_color is None:
                        await send_one(
                            ErrorMessage(
                                code="not_in_room", message="Join a room first."
                            ).model_dump(mode="json")
                        )
                        continue
                    await room.handle_move(seat_color, msg.token_index)

                elif isinstance(msg, ChatMessage):
                    if room is None or seat_color is None:
                        await send_one(
                            ErrorMessage(
                                code="not_in_room", message="Join a room first."
                            ).model_dump(mode="json")
                        )
                        continue
                    await room.handle_chat(seat_color, msg.text)

                elif isinstance(msg, PingMessage):
                    await send_one(PongMessage().model_dump(mode="json"))

        except WebSocketDisconnect:
            pass
        finally:
            if room is not None and seat_color is not None:
                room.remove_human(seat_color)
                if room.is_empty_of_humans():
                    await mgr.close_room(room.code)

    return app


app = create_app()

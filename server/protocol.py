"""Wire protocol: client ↔ server JSON messages.

All messages are tagged dictionaries with a ``type`` field. We use
pydantic for validation so the server rejects malformed messages early
and the client can rely on typed responses.
"""

from __future__ import annotations

from typing import Annotated, Literal

from pydantic import BaseModel, Field

from ludo_rules import Color, GameMode, PlayerSetup, Winner

# ---------- Client → Server -----------------------------------------------


class JoinMessage(BaseModel):
    type: Literal["join"] = "join"
    name: str = Field(min_length=1, max_length=24)
    room_code: str | None = Field(default=None, pattern=r"^[A-Z0-9]{6}$")
    mode: GameMode = GameMode.CLASSIC
    setup: PlayerSetup = PlayerSetup.FOUR_FFA
    fill_with_ai: bool = True


class LeaveMessage(BaseModel):
    type: Literal["leave"] = "leave"


class RollDiceMessage(BaseModel):
    type: Literal["roll_dice"] = "roll_dice"


class MoveMessage(BaseModel):
    type: Literal["move"] = "move"
    token_index: int = Field(ge=0, le=3)


class ChatMessage(BaseModel):
    type: Literal["chat"] = "chat"
    text: str = Field(min_length=1, max_length=200)


class PingMessage(BaseModel):
    type: Literal["ping"] = "ping"


ClientMessage = Annotated[
    JoinMessage | LeaveMessage | RollDiceMessage | MoveMessage | ChatMessage | PingMessage,
    Field(discriminator="type"),
]


class ClientEnvelope(BaseModel):
    """Wrapper used by ``parse_client_message`` for the discriminated union."""

    message: ClientMessage


# ---------- Server → Client -----------------------------------------------


class TokenView(BaseModel):
    color: Color
    token_index: int
    steps_from_start: int
    shielded_until_turn: int


class PlayerView(BaseModel):
    color: Color
    name: str
    is_ai: bool
    team: int
    captures: int
    tokens: list[TokenView]


class GameStateView(BaseModel):
    setup: PlayerSetup
    mode: GameMode
    players: list[PlayerView]
    turn_number: int
    current_player: Color | None
    last_dice_roll: int | None
    consecutive_sixes: int
    winner: Winner
    magic_squares: dict[int, str]


class MoveView(BaseModel):
    color: Color
    token_index: int
    from_steps: int
    new_steps_from_start: int
    is_capture: bool
    captured_color: Color | None
    captured_token_index: int | None
    is_finishing: bool
    leaves_yard: bool


class JoinedMessage(BaseModel):
    type: Literal["joined"] = "joined"
    room_code: str
    seat: Color
    state: GameStateView


class RoomStateMessage(BaseModel):
    type: Literal["room_state"] = "room_state"
    state: GameStateView
    available_moves: list[MoveView]


class DiceRolledMessage(BaseModel):
    type: Literal["dice_rolled"] = "dice_rolled"
    by: Color
    value: int


class MoveAppliedMessage(BaseModel):
    type: Literal["move_applied"] = "move_applied"
    by: Color
    move: MoveView
    captured: list[tuple[Color, int]] = Field(default_factory=list)
    finished_token: bool = False
    triggered_magic: str | None = None
    magic_extra_steps: int = 0


class TurnChangedMessage(BaseModel):
    type: Literal["turn_changed"] = "turn_changed"
    current_player: Color
    turn_number: int


class GameOverMessage(BaseModel):
    type: Literal["game_over"] = "game_over"
    winner: Winner


class ChatBroadcastMessage(BaseModel):
    type: Literal["chat"] = "chat"
    sender: Color
    sender_name: str
    text: str


class ErrorMessage(BaseModel):
    type: Literal["error"] = "error"
    code: str
    message: str


class PongMessage(BaseModel):
    type: Literal["pong"] = "pong"


# ---------- Helpers -------------------------------------------------------


def parse_client_message(payload: dict[str, object]) -> ClientMessage:
    """Validate a raw JSON payload and return the typed client message."""
    return ClientEnvelope(message=payload).message  # type: ignore[arg-type]

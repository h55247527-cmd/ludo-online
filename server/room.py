"""A single multiplayer room, owning one ``GameState`` and N websocket clients."""

from __future__ import annotations

import asyncio
import logging
import random
from collections.abc import Awaitable, Callable
from dataclasses import dataclass, field
from typing import Any

from ludo_rules import (
    Color,
    GameMode,
    GameState,
    GreedyAI,
    LudoEngine,
    Move,
    Player,
    PlayerSetup,
    Winner,
)
from server.protocol import (
    ChatBroadcastMessage,
    DiceRolledMessage,
    ErrorMessage,
    GameOverMessage,
    JoinedMessage,
    MoveAppliedMessage,
    RoomStateMessage,
    TurnChangedMessage,
)
from server.views import move_view, state_view

logger = logging.getLogger(__name__)

ALL_COLORS: list[Color] = [Color.RED, Color.GREEN, Color.YELLOW, Color.BLUE]
TWO_V_TWO_TEAMS: dict[Color, int] = {
    Color.RED: 0,
    Color.GREEN: 1,
    Color.YELLOW: 0,
    Color.BLUE: 1,
}

#: Sender callable that pushes a JSON-serializable payload to one client.
Sender = Callable[[dict[str, Any]], Awaitable[None]]


@dataclass
class Seat:
    """One seat at the table; either occupied by a human or an AI filler."""

    color: Color
    name: str
    is_ai: bool
    sender: Sender | None = None
    connected: bool = False


@dataclass
class Room:
    """A single game room. Holds a ``GameState`` and dispatches engine actions."""

    code: str
    setup: PlayerSetup
    mode: GameMode
    engine: LudoEngine
    fill_with_ai: bool = True
    seats: list[Seat] = field(default_factory=list)
    state: GameState | None = None
    started: bool = False
    closed: bool = False

    def __post_init__(self) -> None:
        if not self.seats:
            for color in ALL_COLORS[: self.setup.player_count]:
                team = TWO_V_TWO_TEAMS[color] if self.setup is PlayerSetup.TWO_V_TWO else 0
                self.seats.append(
                    Seat(color=color, name=f"AI ({color.value})", is_ai=True, connected=False)
                )
                _ = team

    # ---------- Membership --------------------------------------------

    def free_seat(self) -> Seat | None:
        return next((s for s in self.seats if s.is_ai or not s.connected), None)

    def occupied_human_seats(self) -> list[Seat]:
        return [s for s in self.seats if not s.is_ai and s.connected]

    def assign_human(self, name: str, sender: Sender) -> Seat:
        seat = self.free_seat()
        if seat is None:
            raise ValueError("room is full")
        seat.is_ai = False
        seat.name = name
        seat.sender = sender
        seat.connected = True
        return seat

    def remove_human(self, color: Color) -> None:
        for seat in self.seats:
            if seat.color is color:
                seat.connected = False
                seat.sender = None
                if self.fill_with_ai:
                    seat.is_ai = True
                    seat.name = f"AI ({color.value})"
                break

    def is_empty_of_humans(self) -> bool:
        return not any(not s.is_ai for s in self.seats)

    # ---------- Game start --------------------------------------------

    def start(self) -> None:
        """Build the game state and lock the seats."""
        if self.started:
            return
        players = []
        for seat in self.seats:
            team = TWO_V_TWO_TEAMS[seat.color] if self.setup is PlayerSetup.TWO_V_TWO else 0
            players.append(
                Player(color=seat.color, name=seat.name, is_ai=seat.is_ai, team=team)
            )
        self.state = self.engine.new_game(self.setup, self.mode, players)
        self.started = True

    # ---------- Broadcast helpers -------------------------------------

    async def broadcast(self, payload: dict[str, Any]) -> None:
        """Send ``payload`` to every connected human seat."""
        await asyncio.gather(
            *(
                seat.sender(payload)
                for seat in self.seats
                if seat.sender is not None and seat.connected
            ),
            return_exceptions=True,
        )

    async def send_state_to(self, color: Color) -> None:
        """Send the current state plus that player's available moves."""
        if self.state is None:
            return
        seat = next((s for s in self.seats if s.color is color), None)
        if seat is None or seat.sender is None:
            return
        moves: list[Move] = []
        if (
            not self.state.is_game_over()
            and self.state.last_dice_roll is not None
            and self.state.current_player.color is color
        ):
            moves = self.engine.legal_moves(self.state, self.state.last_dice_roll)
        msg = RoomStateMessage(
            state=state_view(self.state),
            available_moves=[move_view(m) for m in moves],
        )
        await seat.sender(msg.model_dump(mode="json"))

    async def push_state_to_all(self) -> None:
        if self.state is None:
            return
        for seat in self.seats:
            if seat.connected and seat.sender is not None:
                await self.send_state_to(seat.color)

    async def send_joined(self, color: Color) -> None:
        seat = next((s for s in self.seats if s.color is color), None)
        if seat is None or seat.sender is None or self.state is None:
            return
        msg = JoinedMessage(
            room_code=self.code,
            seat=color,
            state=state_view(self.state),
        )
        await seat.sender(msg.model_dump(mode="json"))

    async def send_error(self, color: Color, code: str, message: str) -> None:
        seat = next((s for s in self.seats if s.color is color), None)
        if seat is None or seat.sender is None:
            return
        await seat.sender(ErrorMessage(code=code, message=message).model_dump(mode="json"))

    # ---------- Game actions ------------------------------------------

    async def handle_roll(self, color: Color) -> None:
        if self.state is None or self.state.is_game_over():
            return
        if self.state.current_player.color is not color:
            await self.send_error(color, "not_your_turn", "Wait for your turn to roll.")
            return
        if self.state.last_dice_roll is not None:
            await self.send_error(color, "already_rolled", "You already rolled this turn.")
            return
        value = self.engine.roll_dice(self.state)
        await self.broadcast(
            DiceRolledMessage(by=color, value=value).model_dump(mode="json")
        )
        moves = self.engine.legal_moves(self.state, value)
        if not moves:
            # No legal moves -- skip the turn.
            self.engine.end_turn(self.state, grants_extra=False)
            await self._after_turn()
        else:
            await self.push_state_to_all()
            await self._maybe_run_ai()

    async def handle_move(self, color: Color, token_index: int) -> None:
        if self.state is None or self.state.is_game_over():
            return
        if self.state.current_player.color is not color:
            await self.send_error(color, "not_your_turn", "Wait for your turn to move.")
            return
        if self.state.last_dice_roll is None:
            await self.send_error(color, "must_roll_first", "Roll the dice before moving.")
            return
        moves = self.engine.legal_moves(self.state, self.state.last_dice_roll)
        chosen = next((m for m in moves if m.token_index == token_index), None)
        if chosen is None:
            await self.send_error(color, "illegal_move", "That move is not legal.")
            return
        await self._apply_and_advance(chosen)

    async def _apply_and_advance(self, move: Move) -> None:
        assert self.state is not None
        result = self.engine.apply_move(self.state, move)
        await self.broadcast(
            MoveAppliedMessage(
                by=move.color,
                move=move_view(move),
                captured=[(c, i) for c, i in result.captured],
                finished_token=result.finished_token,
                triggered_magic=(
                    result.triggered_magic.value if result.triggered_magic is not None else None
                ),
                magic_extra_steps=result.magic_extra_steps,
            ).model_dump(mode="json")
        )
        if result.game_over:
            await self.broadcast(
                GameOverMessage(winner=result.winner).model_dump(mode="json")
            )
            return

        # End turn (engine handles extra-turn bookkeeping).
        prev_player = self.state.current_player.color
        self.engine.end_turn(self.state, grants_extra=result.grants_extra_turn)
        # Reset dice for the next roll.
        self.state.last_dice_roll = None
        if not result.grants_extra_turn or self.state.current_player.color is not prev_player:
            await self.broadcast(
                TurnChangedMessage(
                    current_player=self.state.current_player.color,
                    turn_number=self.state.turn_number,
                ).model_dump(mode="json")
            )
        await self.push_state_to_all()
        await self._maybe_run_ai()

    async def _after_turn(self) -> None:
        """Send the post-turn state and trigger AI if needed."""
        assert self.state is not None
        self.state.last_dice_roll = None
        await self.broadcast(
            TurnChangedMessage(
                current_player=self.state.current_player.color,
                turn_number=self.state.turn_number,
            ).model_dump(mode="json")
        )
        await self.push_state_to_all()
        await self._maybe_run_ai()

    async def _maybe_run_ai(self, *, ai: GreedyAI | None = None) -> None:
        """If the current player is AI, take its turn(s)."""
        if self.state is None or self.state.is_game_over():
            return
        ai = ai or GreedyAI(rng=random.Random())
        steps = 0
        while (
            not self.state.is_game_over()
            and steps < 200
            and any(s for s in self.seats if s.color is self.state.current_player.color and s.is_ai)
        ):
            steps += 1
            value = self.engine.roll_dice(self.state)
            await self.broadcast(
                DiceRolledMessage(by=self.state.current_player.color, value=value).model_dump(
                    mode="json"
                )
            )
            moves = self.engine.legal_moves(self.state, value)
            if not moves:
                self.engine.end_turn(self.state, grants_extra=False)
                self.state.last_dice_roll = None
                await self.broadcast(
                    TurnChangedMessage(
                        current_player=self.state.current_player.color,
                        turn_number=self.state.turn_number,
                    ).model_dump(mode="json")
                )
                await self.push_state_to_all()
                continue
            chosen = ai.choose(self.state, moves)
            assert chosen is not None
            await self._apply_and_advance_no_recursion(chosen)
            # Loop will re-check whether current player is still an AI.

    async def _apply_and_advance_no_recursion(self, move: Move) -> None:
        """Like ``_apply_and_advance`` but does not recurse into AI processing."""
        assert self.state is not None
        result = self.engine.apply_move(self.state, move)
        await self.broadcast(
            MoveAppliedMessage(
                by=move.color,
                move=move_view(move),
                captured=[(c, i) for c, i in result.captured],
                finished_token=result.finished_token,
                triggered_magic=(
                    result.triggered_magic.value if result.triggered_magic is not None else None
                ),
                magic_extra_steps=result.magic_extra_steps,
            ).model_dump(mode="json")
        )
        if result.game_over:
            await self.broadcast(
                GameOverMessage(winner=result.winner).model_dump(mode="json")
            )
            return
        prev = self.state.current_player.color
        self.engine.end_turn(self.state, grants_extra=result.grants_extra_turn)
        self.state.last_dice_roll = None
        if not result.grants_extra_turn or self.state.current_player.color is not prev:
            await self.broadcast(
                TurnChangedMessage(
                    current_player=self.state.current_player.color,
                    turn_number=self.state.turn_number,
                ).model_dump(mode="json")
            )
        await self.push_state_to_all()

    async def handle_chat(self, color: Color, text: str) -> None:
        seat = next((s for s in self.seats if s.color is color), None)
        if seat is None:
            return
        await self.broadcast(
            ChatBroadcastMessage(sender=color, sender_name=seat.name, text=text).model_dump(
                mode="json"
            )
        )


def winner_after(state: GameState) -> Winner:
    return state.winner

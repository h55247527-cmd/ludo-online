"""Main pygame loop. Connects to the server, renders the game, dispatches input."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from client.network import NetworkClient
from client.render import (
    PALETTE,
    draw_board,
    draw_dice,
    draw_token,
    hovered_token,
)
from client.state import move_from_payload, state_from_payload
from ludo_rules import Color, GameState, Move, Winner

logger = logging.getLogger(__name__)


WINDOW_WIDTH = 880
WINDOW_HEIGHT = 700
BOARD_ORIGIN = (20, 20)
SIDEBAR_X = 640
SIDEBAR_Y = 20
DICE_RECT = (SIDEBAR_X, SIDEBAR_Y, 80, 80)
ROLL_BUTTON_RECT = (SIDEBAR_X, SIDEBAR_Y + 100, 200, 40)


@dataclass
class ClientGame:
    """Holds the mirrored game state and exposes a ``tick`` for the main loop."""

    seat_color: Color | None = None
    state: GameState | None = None
    available_moves: list[Move] = field(default_factory=list)
    last_event: str = ""
    chat_log: list[tuple[str, str]] = field(default_factory=list)
    error: str | None = None

    def apply_message(self, msg: dict[str, Any]) -> None:
        kind = msg.get("type")
        if kind == "joined":
            self.seat_color = Color(msg["seat"])
            self.state = state_from_payload(msg["state"])
            self.last_event = f"Joined room {msg['room_code']} as {self.seat_color.value}"
        elif kind == "room_state":
            self.state = state_from_payload(msg["state"])
            self.available_moves = [move_from_payload(m) for m in msg.get("available_moves", [])]
        elif kind == "dice_rolled":
            self.last_event = f"{msg['by']} rolled {msg['value']}"
        elif kind == "move_applied":
            extras = []
            if msg.get("captured"):
                extras.append("capture!")
            if msg.get("finished_token"):
                extras.append("finished a token!")
            if msg.get("triggered_magic"):
                extras.append(f"magic: {msg['triggered_magic']}")
            self.last_event = f"{msg['by']} moved" + (" — " + ", ".join(extras) if extras else "")
        elif kind == "turn_changed":
            self.last_event = f"Turn → {msg['current_player']}"
        elif kind == "game_over":
            winner = msg["winner"]
            self.last_event = f"Game over — winner: {winner}"
        elif kind == "chat":
            self.chat_log.append((msg["sender_name"], msg["text"]))
            if len(self.chat_log) > 8:
                self.chat_log = self.chat_log[-8:]
        elif kind == "error":
            self.error = f"[{msg['code']}] {msg['message']}"
        elif kind == "pong":
            pass


def run(
    *,
    server_url: str,
    name: str,
    setup: str,
    mode: str,
    room_code: str | None = None,
    headless: bool = False,
    max_frames: int | None = None,
) -> ClientGame:
    """Run the pygame client. Returns the final ``ClientGame`` object.

    ``headless`` uses the SDL ``dummy`` driver for tests / CI.
    ``max_frames`` exits after the given number of frames (also for tests).
    """
    import os

    if headless:
        os.environ.setdefault("SDL_VIDEODRIVER", "dummy")
        os.environ.setdefault("SDL_AUDIODRIVER", "dummy")

    import pygame

    pygame.init()
    screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
    pygame.display.set_caption("ludo-online")
    clock = pygame.time.Clock()
    font = pygame.font.SysFont("Arial", 18)
    big_font = pygame.font.SysFont("Arial", 22, bold=True)

    game = ClientGame()

    net = NetworkClient(server_url)
    if not headless:
        net.start()
        join_payload: dict[str, Any] = {
            "type": "join",
            "name": name,
            "setup": setup,
            "mode": mode,
        }
        if room_code:
            join_payload["room_code"] = room_code
        net.send(join_payload)

    running = True
    frame_count = 0
    while running:
        frame_count += 1
        if max_frames is not None and frame_count > max_frames:
            running = False

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                _handle_click(event.pos, game, net)

        for msg in net.drain_inbox():
            game.apply_message(msg)

        _render(screen, font, big_font, game)
        pygame.display.flip()
        clock.tick(60)

    net.stop()
    pygame.quit()
    return game


def _handle_click(pos: tuple[int, int], game: ClientGame, net: NetworkClient) -> None:
    import pygame

    if game.state is None:
        return

    # Roll button
    roll_rect = pygame.Rect(*ROLL_BUTTON_RECT)
    if roll_rect.collidepoint(pos):
        net.send({"type": "roll_dice"})
        return

    # Token clicks
    if game.state.is_game_over():
        return
    if game.seat_color is None or game.state.current_player.color is not game.seat_color:
        return
    token = hovered_token(
        game.state, game.available_moves, pos, BOARD_ORIGIN[0], BOARD_ORIGIN[1]
    )
    if token is not None:
        net.send({"type": "move", "token_index": token.token_index})


def _render(
    screen: Any,
    font: Any,
    big_font: Any,
    game: ClientGame,
) -> None:
    import pygame

    screen.fill(PALETTE["bg"])
    draw_board(screen, BOARD_ORIGIN[0], BOARD_ORIGIN[1])

    if game.state is not None:
        legal_indices = {(m.color, m.token_index) for m in game.available_moves}
        for player in game.state.players:
            for token in player.tokens:
                highlighted = (token.color, token.token_index) in legal_indices and (
                    game.state.current_player.color is token.color
                )
                draw_token(
                    screen,
                    token,
                    BOARD_ORIGIN[0],
                    BOARD_ORIGIN[1],
                    highlighted=highlighted,
                )

    # Sidebar
    if game.state is not None:
        draw_dice(screen, game.state.last_dice_roll, DICE_RECT[0], DICE_RECT[1])

        roll_rect = pygame.Rect(*ROLL_BUTTON_RECT)
        is_my_turn = (
            game.seat_color is not None
            and game.state is not None
            and not game.state.is_game_over()
            and game.state.current_player.color is game.seat_color
            and game.state.last_dice_roll is None
        )
        button_color = PALETTE["highlight"] if is_my_turn else PALETTE["muted"]
        pygame.draw.rect(screen, button_color, roll_rect, border_radius=8)
        text = big_font.render("Roll Dice", True, PALETTE["grid_line"])
        screen.blit(text, text.get_rect(center=roll_rect.center))

        cur = game.state.current_player.color.value if not game.state.is_game_over() else "—"
        info_lines = [
            f"You: {game.seat_color.value if game.seat_color else '—'}",
            f"Turn: {cur}",
            f"Mode: {game.state.mode.value}",
            f"Setup: {game.state.setup.value}",
        ]
        if game.state.winner is not Winner.NONE:
            info_lines.append(f"Winner: {game.state.winner.value}")
        for i, line in enumerate(info_lines):
            screen.blit(font.render(line, True, PALETTE["text"]), (SIDEBAR_X, 160 + i * 24))
    else:
        screen.blit(
            font.render("Connecting…", True, PALETTE["text"]), (SIDEBAR_X, SIDEBAR_Y)
        )

    if game.last_event:
        screen.blit(font.render(game.last_event, True, PALETTE["muted"]), (20, 640))
    if game.error:
        screen.blit(font.render(game.error, True, PALETTE["yard_red"]), (20, 666))


__all__ = ["ClientGame", "run"]

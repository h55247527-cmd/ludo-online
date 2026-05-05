"""Main pygame loop. Connects to the server, renders, animates, dispatches input."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from typing import Any

from client.animation import (
    CaptureFlashAnimation,
    DiceRollAnimation,
    TokenMoveAnimation,
)
from client.geometry import (
    CELL_PIXELS,
    HOME_COLUMN_COORDS,
    MAIN_TRACK_COORDS,
    YARD_SLOT_COORDS,
    color_start_track_index,
    token_grid_position,
)
from client.network import NetworkClient
from client.render import (
    board_pixel_size,
    draw_background,
    draw_board,
    draw_capture_flash,
    draw_chat_panel,
    draw_dice,
    draw_panel,
    draw_token,
    draw_token_at_pixel,
    draw_win_overlay,
    hovered_token,
)
from client.theme import COLOR_FILL, PALETTE
from ludo_rules import Color, GameState, Move, Token, Winner
from ludo_rules.board import HOME_COLUMN_SIZE, MAIN_TRACK_LENGTH

logger = logging.getLogger(__name__)


WINDOW_WIDTH = 1100
WINDOW_HEIGHT = 760
BOARD_ORIGIN = (24, 24)
SIDEBAR_X = 660
SIDEBAR_Y = 24
SIDEBAR_WIDTH = WINDOW_WIDTH - SIDEBAR_X - 24
DICE_RECT = (SIDEBAR_X + 16, SIDEBAR_Y + 16, 80, 80)
ROLL_BUTTON_RECT = (SIDEBAR_X + 120, SIDEBAR_Y + 16, 200, 80)
INFO_PANEL_RECT = (SIDEBAR_X, SIDEBAR_Y, SIDEBAR_WIDTH, 220)
EVENT_PANEL_RECT = (SIDEBAR_X, SIDEBAR_Y + 240, SIDEBAR_WIDTH, 200)
CHAT_PANEL_RECT = (SIDEBAR_X, SIDEBAR_Y + 460, SIDEBAR_WIDTH, 280)


def _cell_for_steps(color: Color, steps_from_start: int) -> tuple[int, int]:
    """Where does a token of ``color`` sit at ``steps_from_start``?"""
    if steps_from_start < 0:
        # In yard. The slot index is unknown without the token, fall back to
        # the first slot — only used when we don't have a Token instance.
        return YARD_SLOT_COORDS[color][0]
    if steps_from_start < MAIN_TRACK_LENGTH:
        absolute = (color_start_track_index(color) + steps_from_start) % MAIN_TRACK_LENGTH
        return MAIN_TRACK_COORDS[absolute]
    if steps_from_start < MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1:
        idx = steps_from_start - MAIN_TRACK_LENGTH
        return HOME_COLUMN_COORDS[color][idx]
    return (7, 7)


@dataclass
class _PendingMove:
    """A move_applied message waiting for the matching room_state update."""

    color: Color
    token_index: int
    from_steps: int
    new_steps_from_start: int
    captured: dict[str, Any] | None
    triggered_magic: str | None


@dataclass
class ClientGame:
    """Holds the mirrored game state and animations for the main loop."""

    seat_color: Color | None = None
    state: GameState | None = None
    available_moves: list[Move] = field(default_factory=list)
    last_event: str = ""
    event_log: list[str] = field(default_factory=list)
    chat_log: list[tuple[str, str]] = field(default_factory=list)
    error: str | None = None

    pending_move: _PendingMove | None = None
    dice_anim: DiceRollAnimation | None = None
    token_anims: list[TokenMoveAnimation] = field(default_factory=list)
    flashes: list[CaptureFlashAnimation] = field(default_factory=list)

    chat_input: str = ""
    chat_input_active: bool = False

    winner_announced: Winner | None = None

    # Injected by run() so apply_message can drive animations with timestamps.
    now_ms: float = 0.0

    def _push_event(self, line: str) -> None:
        self.last_event = line
        self.event_log.append(line)
        if len(self.event_log) > 20:
            self.event_log = self.event_log[-20:]

    def apply_message(self, msg: dict[str, Any]) -> None:
        kind = msg.get("type")
        if kind == "joined":
            self.seat_color = Color(msg["seat"])
            self.state = state_from_payload_safe(msg["state"])
            self._push_event(f"Joined room {msg['room_code']} as {self.seat_color.value}")
        elif kind == "room_state":
            previous = self.state
            self.state = state_from_payload_safe(msg["state"])
            self.available_moves = [
                move_from_payload_safe(m) for m in msg.get("available_moves", [])
            ]
            self._maybe_finish_pending_move(previous)
        elif kind == "dice_rolled":
            value = int(msg["value"])
            self._push_event(f"{msg['by']} rolled {value}")
            self.dice_anim = DiceRollAnimation(final=value, started_at_ms=self.now_ms)
        elif kind == "move_applied":
            extras = []
            if msg.get("captured"):
                extras.append("capture!")
            if msg.get("finished_token"):
                extras.append("finished a token!")
            if msg.get("triggered_magic"):
                extras.append(f"magic: {msg['triggered_magic']}")
            self._push_event(
                f"{msg['by']} moved" + (" — " + ", ".join(extras) if extras else "")
            )
            mv = msg["move"]
            self.pending_move = _PendingMove(
                color=Color(mv["color"]),
                token_index=int(mv["token_index"]),
                from_steps=int(mv["from_steps"]),
                new_steps_from_start=int(mv["new_steps_from_start"]),
                captured=msg.get("captured"),
                triggered_magic=msg.get("triggered_magic"),
            )
        elif kind == "turn_changed":
            self._push_event(f"Turn → {msg['current_player']}")
        elif kind == "game_over":
            winner = msg["winner"]
            self._push_event(f"Game over — winner: {winner}")
            try:
                self.winner_announced = Winner(winner)
            except ValueError:
                self.winner_announced = Winner.NONE
        elif kind == "chat":
            self.chat_log.append((msg["sender_name"], msg["text"]))
            if len(self.chat_log) > 200:
                self.chat_log = self.chat_log[-200:]
        elif kind == "error":
            self.error = f"[{msg['code']}] {msg['message']}"
        elif kind == "pong":
            pass

    def _maybe_finish_pending_move(self, previous: GameState | None) -> None:
        """Schedule a token-move tween for the queued move, if any."""
        if self.pending_move is None or self.state is None:
            return
        pm = self.pending_move
        self.pending_move = None

        # Compute from_cell using the previous state if available, else fall
        # back to deriving from steps.
        from_cell: tuple[int, int]
        from_cell = _cell_for_steps(pm.color, pm.from_steps)
        if previous is not None:
            player_prev = previous.player_by_color(pm.color)
            if player_prev is not None and 0 <= pm.token_index < len(player_prev.tokens):
                from_cell = token_grid_position(player_prev.tokens[pm.token_index])

        # Compute to_cell from the new state.
        to_cell = _cell_for_steps(pm.color, pm.new_steps_from_start)
        player = self.state.player_by_color(pm.color)
        if player is not None and 0 <= pm.token_index < len(player.tokens):
            to_cell = token_grid_position(player.tokens[pm.token_index])

        if from_cell != to_cell:
            self.token_anims.append(
                TokenMoveAnimation(
                    color=pm.color,
                    token_index=pm.token_index,
                    from_cell=from_cell,
                    to_cell=to_cell,
                    started_at_ms=self.now_ms,
                )
            )
        if pm.captured:
            self.flashes.append(
                CaptureFlashAnimation(cell=to_cell, started_at_ms=self.now_ms)
            )

    def prune_finished_animations(self) -> None:
        self.token_anims = [a for a in self.token_anims if not a.is_done(self.now_ms)]
        self.flashes = [f for f in self.flashes if not f.is_done(self.now_ms)]
        if self.dice_anim is not None and self.dice_anim.is_done(self.now_ms):
            self.dice_anim = None

    def is_animating_token(self, color: Color, token_index: int) -> bool:
        return any(
            a.color is color and a.token_index == token_index for a in self.token_anims
        )

    def find_token_anim(self, color: Color, token_index: int) -> TokenMoveAnimation | None:
        for a in self.token_anims:
            if a.color is color and a.token_index == token_index:
                return a
        return None


def state_from_payload_safe(payload: dict[str, Any]) -> GameState:
    """Wrap state_from_payload for cleaner imports inside apply_message."""
    from client.state import state_from_payload

    return state_from_payload(payload)


def move_from_payload_safe(payload: dict[str, Any]) -> Move:
    from client.state import move_from_payload

    return move_from_payload(payload)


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
    big_font = pygame.font.SysFont("Arial", 28, bold=True)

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

        game.now_ms = pygame.time.get_ticks()

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                running = False
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                _handle_click(event.pos, game, net)
            elif event.type == pygame.KEYDOWN:
                _handle_key(event, game, net)

        for msg in net.drain_inbox():
            game.apply_message(msg)

        game.prune_finished_animations()
        _render(screen, font, big_font, game)
        pygame.display.flip()
        clock.tick(60)

    net.stop()
    pygame.quit()
    return game


def _handle_click(pos: tuple[int, int], game: ClientGame, net: NetworkClient) -> None:
    import pygame

    # Toggle chat input focus.
    chat_rect = pygame.Rect(*CHAT_PANEL_RECT)
    input_rect = pygame.Rect(
        chat_rect.x + 8, chat_rect.bottom - 36, chat_rect.width - 16, 28
    )
    if input_rect.collidepoint(pos):
        game.chat_input_active = True
        return
    if not chat_rect.collidepoint(pos):
        game.chat_input_active = False

    if game.state is None:
        return

    roll_rect = pygame.Rect(*ROLL_BUTTON_RECT)
    if roll_rect.collidepoint(pos):
        net.send({"type": "roll_dice"})
        return

    if game.state.is_game_over():
        return
    if game.seat_color is None or game.state.current_player.color is not game.seat_color:
        return
    token = hovered_token(
        game.state, game.available_moves, pos, BOARD_ORIGIN[0], BOARD_ORIGIN[1]
    )
    if token is not None:
        net.send({"type": "move", "token_index": token.token_index})


def _handle_key(event: Any, game: ClientGame, net: NetworkClient) -> None:
    import pygame

    if not game.chat_input_active:
        if event.key == pygame.K_RETURN:
            game.chat_input_active = True
        return

    if event.key == pygame.K_RETURN:
        text = game.chat_input.strip()
        if text:
            net.send({"type": "chat", "text": text})
        game.chat_input = ""
        game.chat_input_active = False
    elif event.key == pygame.K_ESCAPE:
        game.chat_input = ""
        game.chat_input_active = False
    elif event.key == pygame.K_BACKSPACE:
        game.chat_input = game.chat_input[:-1]
    else:
        char = event.unicode
        if char and char.isprintable() and len(game.chat_input) < 120:
            game.chat_input += char


def _moving_pixel_position(
    token: Token, anim: TokenMoveAnimation, now_ms: float
) -> tuple[int, int]:
    col_f, row_f = anim.position_at(now_ms)
    cx = BOARD_ORIGIN[0] + int(col_f * CELL_PIXELS) + CELL_PIXELS // 2
    cy = BOARD_ORIGIN[1] + int(row_f * CELL_PIXELS) + CELL_PIXELS // 2
    return cx, cy


def _render(
    screen: Any,
    font: Any,
    big_font: Any,
    game: ClientGame,
) -> None:
    import pygame

    draw_background(screen)

    magic_squares = (
        {int(k): str(v) for k, v in game.state.magic_squares.items()}
        if game.state and game.state.magic_squares
        else None
    )
    draw_board(screen, BOARD_ORIGIN[0], BOARD_ORIGIN[1], magic_squares=magic_squares)

    # Capture flashes go above the board but below the tokens for a soft glow.
    for flash in game.flashes:
        draw_capture_flash(
            screen,
            flash.cell,
            flash.alpha_at(game.now_ms),
            BOARD_ORIGIN[0],
            BOARD_ORIGIN[1],
        )

    if game.state is not None:
        legal_indices = {(m.color, m.token_index) for m in game.available_moves}
        # Static tokens
        for player in game.state.players:
            for token in player.tokens:
                if game.is_animating_token(token.color, token.token_index):
                    continue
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
        # Animated tokens (drawn last, on top)
        for player in game.state.players:
            for token in player.tokens:
                anim = game.find_token_anim(token.color, token.token_index)
                if anim is None:
                    continue
                cx, cy = _moving_pixel_position(token, anim, game.now_ms)
                draw_token_at_pixel(screen, token.color, cx, cy)

    # Sidebar panels
    draw_panel(screen, INFO_PANEL_RECT)
    draw_panel(screen, EVENT_PANEL_RECT)

    # Dice
    dice_value: int | None = None
    if game.dice_anim is not None:
        dice_value = game.dice_anim.value_at(game.now_ms)
    elif game.state is not None:
        dice_value = game.state.last_dice_roll
    draw_dice(screen, dice_value, DICE_RECT[0], DICE_RECT[1])

    # Roll button
    roll_rect = pygame.Rect(*ROLL_BUTTON_RECT)
    is_my_turn = (
        game.seat_color is not None
        and game.state is not None
        and not game.state.is_game_over()
        and game.state.current_player.color is game.seat_color
        and game.state.last_dice_roll is None
        and game.dice_anim is None
    )
    button_color = PALETTE["highlight"] if is_my_turn else PALETTE["panel_border"]
    pygame.draw.rect(screen, button_color, roll_rect, border_radius=10)
    text = big_font.render("Roll", True, PALETTE["grid_line"])
    screen.blit(text, text.get_rect(center=roll_rect.center))

    # Status text
    if game.state is None:
        screen.blit(
            font.render("Connecting…", True, PALETTE["text"]),
            (INFO_PANEL_RECT[0] + 16, INFO_PANEL_RECT[1] + 110),
        )
    else:
        cur = game.state.current_player.color.value if not game.state.is_game_over() else "—"
        info_lines = [
            f"You:    {game.seat_color.value if game.seat_color else '—'}",
            f"Turn:   {cur}",
            f"Mode:   {game.state.mode.value}",
            f"Setup:  {game.state.setup.value}",
        ]
        for i, line in enumerate(info_lines):
            screen.blit(
                font.render(line, True, PALETTE["text"]),
                (INFO_PANEL_RECT[0] + 16, INFO_PANEL_RECT[1] + 110 + i * 22),
            )
        # color swatch for current player
        cur_color = game.state.current_player.color
        pygame.draw.circle(
            screen,
            COLOR_FILL[cur_color],
            (INFO_PANEL_RECT[0] + INFO_PANEL_RECT[2] - 32, INFO_PANEL_RECT[1] + 132),
            14,
        )

    # Event log
    title = font.render("Event log", True, PALETTE["text"])
    screen.blit(title, (EVENT_PANEL_RECT[0] + 16, EVENT_PANEL_RECT[1] + 8))
    line_h = font.get_linesize()
    available = EVENT_PANEL_RECT[3] - 36
    max_lines = max(1, available // line_h)
    visible = game.event_log[-max_lines:]
    for i, line in enumerate(visible):
        screen.blit(
            font.render(line, True, PALETTE["text_muted"]),
            (EVENT_PANEL_RECT[0] + 16, EVENT_PANEL_RECT[1] + 32 + i * line_h),
        )

    # Chat panel
    draw_chat_panel(
        screen, CHAT_PANEL_RECT, game.chat_log, game.chat_input, game.chat_input_active, font
    )

    # Errors
    if game.error:
        err_rect = (24, board_pixel_size() + 40, 600, 28)
        pygame.draw.rect(screen, PALETTE["accent"], err_rect, border_radius=6)
        screen.blit(
            font.render(game.error, True, PALETTE["text"]),
            (err_rect[0] + 8, err_rect[1] + 4),
        )

    # Win overlay
    winner = game.winner_announced
    if winner is None and game.state is not None and game.state.is_game_over():
        winner = game.state.winner
    if winner is not None and winner is not Winner.NONE:
        draw_win_overlay(screen, winner, font, big_font)


__all__ = ["ClientGame", "run"]

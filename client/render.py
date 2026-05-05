"""Rendering: draw the board, tokens, dice, and HUD with pygame primitives.

The drawing functions are intentionally simple shapes (rounded rects and
circles) so the client has zero asset dependencies.
"""

from __future__ import annotations

from typing import Any

from client.geometry import (
    BOARD_GRID_SIZE,
    CELL_PIXELS,
    CENTER_COORD,
    HOME_COLUMN_COORDS,
    MAIN_TRACK_COORDS,
    YARD_SLOT_COORDS,
    grid_to_pixel,
    token_grid_position,
)
from client.theme import (
    COLOR_FILL,
    HOME_COLUMN_FILL,
    MAGIC_GLYPHS,
    PALETTE,
)
from ludo_rules import (
    SAFE_SQUARES,
    Color,
    GameState,
    Move,
    Token,
    Winner,
)


def board_pixel_size() -> int:
    return BOARD_GRID_SIZE * CELL_PIXELS


def draw_background(surface: Any) -> None:
    """Vertical gradient background fill."""
    import pygame

    rect = surface.get_rect()
    top = PALETTE["bg_top"]
    bottom = PALETTE["bg_bottom"]
    height = rect.height
    for y in range(height):
        t = y / max(1, height - 1)
        color = (
            int(top[0] + (bottom[0] - top[0]) * t),
            int(top[1] + (bottom[1] - top[1]) * t),
            int(top[2] + (bottom[2] - top[2]) * t),
        )
        pygame.draw.line(surface, color, (rect.left, y), (rect.right, y))


def draw_panel(surface: Any, rect: tuple[int, int, int, int]) -> None:
    """Rounded sidebar/chat panel with subtle border."""
    import pygame

    r = pygame.Rect(*rect)
    pygame.draw.rect(surface, PALETTE["panel"], r, border_radius=12)
    pygame.draw.rect(surface, PALETTE["panel_border"], r, 2, border_radius=12)


def draw_board(
    surface: Any,
    origin_x: int,
    origin_y: int,
    *,
    magic_squares: dict[int, str] | None = None,
) -> None:
    """Draw the static board: yards, track, home columns, center, magic tiles."""
    import pygame

    size = board_pixel_size()
    # Outer frame
    pygame.draw.rect(
        surface,
        PALETTE["panel_border"],
        (origin_x - 6, origin_y - 6, size + 12, size + 12),
        border_radius=14,
    )
    pygame.draw.rect(
        surface,
        PALETTE["board_bg"],
        (origin_x, origin_y, size, size),
        border_radius=8,
    )

    # Yards (rounded rects, lighter inner well)
    yard_specs = [
        (Color.RED, (0, 0, 6, 6)),
        (Color.GREEN, (9, 0, 6, 6)),
        (Color.YELLOW, (9, 9, 6, 6)),
        (Color.BLUE, (0, 9, 6, 6)),
    ]
    for color, (col, row, w, h) in yard_specs:
        rect = pygame.Rect(
            origin_x + col * CELL_PIXELS,
            origin_y + row * CELL_PIXELS,
            w * CELL_PIXELS,
            h * CELL_PIXELS,
        )
        pygame.draw.rect(surface, COLOR_FILL[color], rect, border_radius=10)
        inner = rect.inflate(-CELL_PIXELS, -CELL_PIXELS)
        pygame.draw.rect(surface, PALETTE["board_inner"], inner, border_radius=8)

    # Main track cells
    for idx, (col, row) in enumerate(MAIN_TRACK_COORDS):
        rect = pygame.Rect(
            origin_x + col * CELL_PIXELS,
            origin_y + row * CELL_PIXELS,
            CELL_PIXELS,
            CELL_PIXELS,
        )
        is_safe = idx in SAFE_SQUARES
        fill = PALETTE["safe_cell"] if is_safe else PALETTE["track_cell"]
        pygame.draw.rect(surface, fill, rect)
        pygame.draw.rect(surface, PALETTE["grid_line"], rect, 1)
        if is_safe:
            # small star marker via four-petal rectangles
            cx, cy = rect.center
            pygame.draw.circle(surface, PALETTE["panel_border"], (cx, cy), 4)

    # Home columns
    for color, cells in HOME_COLUMN_COORDS.items():
        for col, row in cells:
            rect = pygame.Rect(
                origin_x + col * CELL_PIXELS,
                origin_y + row * CELL_PIXELS,
                CELL_PIXELS,
                CELL_PIXELS,
            )
            pygame.draw.rect(surface, HOME_COLUMN_FILL[color], rect)
            pygame.draw.rect(surface, PALETTE["grid_line"], rect, 1)

    # Center finish — circle within square
    cc, cr = CENTER_COORD
    cx = origin_x + cc * CELL_PIXELS + CELL_PIXELS // 2
    cy = origin_y + cr * CELL_PIXELS + CELL_PIXELS // 2
    pygame.draw.rect(
        surface,
        PALETTE["highlight"],
        (origin_x + cc * CELL_PIXELS, origin_y + cr * CELL_PIXELS, CELL_PIXELS, CELL_PIXELS),
    )
    pygame.draw.circle(surface, PALETTE["accent"], (cx, cy), CELL_PIXELS // 2 - 2)
    pygame.draw.circle(surface, PALETTE["grid_line"], (cx, cy), CELL_PIXELS // 2 - 2, 2)

    # Yard slot indicators (small circles in each slot)
    for slots in YARD_SLOT_COORDS.values():
        for col, row in slots:
            x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
            pygame.draw.circle(surface, PALETTE["board_bg"], (x, y), CELL_PIXELS // 2 - 4)
            pygame.draw.circle(surface, PALETTE["grid_line"], (x, y), CELL_PIXELS // 2 - 4, 2)

    # Magic tile glyphs on top of track cells
    if magic_squares:
        font = pygame.font.SysFont("Arial", CELL_PIXELS // 2, bold=True)
        for abs_pos, effect in magic_squares.items():
            if 0 <= abs_pos < len(MAIN_TRACK_COORDS):
                col, row = MAIN_TRACK_COORDS[abs_pos]
                x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
                pygame.draw.circle(surface, PALETTE["magic_tile"], (x, y), CELL_PIXELS // 2 - 8)
                glyph = MAGIC_GLYPHS.get(effect, "?")
                text = font.render(glyph, True, (255, 255, 255))
                surface.blit(text, text.get_rect(center=(x, y)))


def draw_token_at_pixel(
    surface: Any,
    color: Color,
    cx: int,
    cy: int,
    *,
    highlighted: bool = False,
    shielded: bool = False,
) -> None:
    """Draw a token centered at pixel (cx, cy)."""
    import pygame

    radius = CELL_PIXELS // 2 - 6
    # subtle drop shadow
    pygame.draw.circle(surface, (0, 0, 0), (cx + 2, cy + 2), radius + 1)

    if highlighted:
        pygame.draw.circle(surface, PALETTE["highlight"], (cx, cy), radius + 5)
    if shielded:
        pygame.draw.circle(surface, PALETTE["safe_cell"], (cx, cy), radius + 3)
    pygame.draw.circle(surface, COLOR_FILL[color], (cx, cy), radius)
    # inner light spot for a glossy look
    pygame.draw.circle(
        surface,
        tuple(min(255, c + 40) for c in COLOR_FILL[color]),
        (cx - radius // 3, cy - radius // 3),
        max(2, radius // 4),
    )
    pygame.draw.circle(surface, PALETTE["grid_line"], (cx, cy), radius, 2)


def draw_token(
    surface: Any,
    token: Token,
    origin_x: int,
    origin_y: int,
    *,
    highlighted: bool = False,
) -> None:
    """Draw a single token at its current logical position."""
    col, row = token_grid_position(token)
    x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
    draw_token_at_pixel(
        surface,
        token.color,
        x,
        y,
        highlighted=highlighted,
        shielded=token.shielded_until_turn > 0,
    )


def draw_dice(surface: Any, value: int | None, x: int, y: int, size: int = 80) -> None:
    """Draw a dice face with the given value (1-6), or '-' if value is None."""
    import pygame

    rect = pygame.Rect(x, y, size, size)
    pygame.draw.rect(surface, PALETTE["track_cell"], rect, border_radius=10)
    pygame.draw.rect(surface, PALETTE["grid_line"], rect, 3, border_radius=10)

    if value is None:
        font = pygame.font.SysFont("Arial", size // 2, bold=True)
        text = font.render("-", True, PALETTE["grid_line"])
        surface.blit(text, text.get_rect(center=rect.center))
        return

    pip_layout = {
        1: [(0.5, 0.5)],
        2: [(0.25, 0.25), (0.75, 0.75)],
        3: [(0.25, 0.25), (0.5, 0.5), (0.75, 0.75)],
        4: [(0.25, 0.25), (0.75, 0.25), (0.25, 0.75), (0.75, 0.75)],
        5: [(0.25, 0.25), (0.75, 0.25), (0.5, 0.5), (0.25, 0.75), (0.75, 0.75)],
        6: [
            (0.25, 0.2), (0.75, 0.2),
            (0.25, 0.5), (0.75, 0.5),
            (0.25, 0.8), (0.75, 0.8),
        ],
    }
    for fx, fy in pip_layout[value]:
        cx = x + int(fx * size)
        cy = y + int(fy * size)
        pygame.draw.circle(surface, PALETTE["grid_line"], (cx, cy), max(3, size // 14))


def draw_capture_flash(
    surface: Any,
    cell: tuple[int, int],
    alpha: float,
    origin_x: int,
    origin_y: int,
) -> None:
    """Yellow burst on a cell (for capture / magic visualisations)."""
    import pygame

    if alpha <= 0:
        return
    col, row = cell
    x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
    radius = int(CELL_PIXELS * (0.5 + alpha * 0.5))
    flash = pygame.Surface((radius * 2, radius * 2), pygame.SRCALPHA)
    pygame.draw.circle(
        flash,
        (*PALETTE["highlight"], int(180 * alpha)),
        (radius, radius),
        radius,
    )
    surface.blit(flash, (x - radius, y - radius))


def draw_chat_panel(
    surface: Any,
    rect: tuple[int, int, int, int],
    log: list[tuple[str, str]],
    input_text: str,
    input_active: bool,
    font: Any,
) -> None:
    import pygame

    r = pygame.Rect(*rect)
    draw_panel(surface, rect)
    title = font.render("Chat", True, PALETTE["text"])
    surface.blit(title, (r.x + 12, r.y + 8))

    # log
    line_height = font.get_linesize()
    available = r.height - 60
    max_lines = max(1, available // line_height)
    visible = log[-max_lines:]
    y = r.y + 32
    for sender, text in visible:
        line = font.render(f"{sender}: {text}", True, PALETTE["text_muted"])
        surface.blit(line, (r.x + 12, y))
        y += line_height

    # input box
    box_rect = pygame.Rect(r.x + 8, r.bottom - 36, r.width - 16, 28)
    pygame.draw.rect(surface, PALETTE["bg_bottom"], box_rect, border_radius=6)
    pygame.draw.rect(
        surface,
        PALETTE["highlight"] if input_active else PALETTE["panel_border"],
        box_rect,
        2,
        border_radius=6,
    )
    label = font.render(
        input_text or ("Type message…" if input_active else "Click to chat"),
        True,
        PALETTE["text"] if input_text else PALETTE["text_muted"],
    )
    surface.blit(label, (box_rect.x + 8, box_rect.y + 5))


def draw_win_overlay(surface: Any, winner: Winner, font: Any, big_font: Any) -> None:
    import pygame

    rect = surface.get_rect()
    overlay = pygame.Surface(rect.size, pygame.SRCALPHA)
    overlay.fill((*PALETTE["win_overlay"], 200))
    surface.blit(overlay, (0, 0))

    label = "You all played well!" if winner is Winner.NONE else f"Winner: {winner.value}"
    title = big_font.render("GAME OVER", True, PALETTE["highlight"])
    surface.blit(title, title.get_rect(center=(rect.centerx, rect.centery - 30)))
    sub = font.render(label, True, PALETTE["text"])
    surface.blit(sub, sub.get_rect(center=(rect.centerx, rect.centery + 10)))


def hovered_token(
    state: GameState,
    available_moves: list[Move],
    mouse_pos: tuple[int, int],
    origin_x: int,
    origin_y: int,
) -> Token | None:
    """Return the player's token under the mouse, restricted to legal moves."""
    radius = CELL_PIXELS // 2 - 6
    legal_token_indices = {m.token_index for m in available_moves}
    player = state.current_player
    for token in player.tokens:
        if token.token_index not in legal_token_indices:
            continue
        col, row = token_grid_position(token)
        cx, cy = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
        dx = mouse_pos[0] - cx
        dy = mouse_pos[1] - cy
        if dx * dx + dy * dy <= radius * radius:
            return token
    return None


__all__ = [
    "PALETTE",
    "board_pixel_size",
    "draw_background",
    "draw_board",
    "draw_capture_flash",
    "draw_chat_panel",
    "draw_dice",
    "draw_panel",
    "draw_token",
    "draw_token_at_pixel",
    "draw_win_overlay",
    "hovered_token",
]

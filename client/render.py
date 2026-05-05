"""Rendering: draw the board, tokens, dice, and HUD with pygame primitives.

The drawing functions are intentionally simple shapes (rounded rects and
circles) so the client has zero asset dependencies. PR 4 will swap these
for themed sprites and animations.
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
from ludo_rules import (
    SAFE_SQUARES,
    Color,
    GameState,
    Move,
    Token,
)

# RGB color values used across the UI.
PALETTE: dict[str, tuple[int, int, int]] = {
    "bg": (32, 30, 36),
    "board_bg": (245, 240, 230),
    "yard_red": (220, 70, 70),
    "yard_green": (70, 180, 90),
    "yard_yellow": (235, 200, 60),
    "yard_blue": (70, 130, 220),
    "track_cell": (255, 252, 245),
    "safe_cell": (210, 220, 255),
    "home_cell_red": (255, 215, 215),
    "home_cell_green": (215, 245, 220),
    "home_cell_yellow": (250, 240, 195),
    "home_cell_blue": (215, 230, 255),
    "grid_line": (40, 40, 50),
    "text": (245, 245, 250),
    "muted": (180, 180, 190),
    "highlight": (255, 215, 80),
}


COLOR_FILL: dict[Color, tuple[int, int, int]] = {
    Color.RED: PALETTE["yard_red"],
    Color.GREEN: PALETTE["yard_green"],
    Color.YELLOW: PALETTE["yard_yellow"],
    Color.BLUE: PALETTE["yard_blue"],
}

HOME_COLUMN_FILL: dict[Color, tuple[int, int, int]] = {
    Color.RED: PALETTE["home_cell_red"],
    Color.GREEN: PALETTE["home_cell_green"],
    Color.YELLOW: PALETTE["home_cell_yellow"],
    Color.BLUE: PALETTE["home_cell_blue"],
}


def board_pixel_size() -> int:
    return BOARD_GRID_SIZE * CELL_PIXELS


def draw_board(surface: Any, origin_x: int, origin_y: int) -> None:
    """Draw the static board background, yards, track, and home columns."""
    import pygame

    size = board_pixel_size()
    pygame.draw.rect(surface, PALETTE["board_bg"], (origin_x, origin_y, size, size))

    # Yards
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
        pygame.draw.rect(surface, COLOR_FILL[color], rect)
        pygame.draw.rect(surface, PALETTE["grid_line"], rect, 2)

    # Main track cells
    for idx, (col, row) in enumerate(MAIN_TRACK_COORDS):
        rect = pygame.Rect(
            origin_x + col * CELL_PIXELS,
            origin_y + row * CELL_PIXELS,
            CELL_PIXELS,
            CELL_PIXELS,
        )
        fill = PALETTE["safe_cell"] if idx in SAFE_SQUARES else PALETTE["track_cell"]
        pygame.draw.rect(surface, fill, rect)
        pygame.draw.rect(surface, PALETTE["grid_line"], rect, 1)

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

    # Center finish square
    cc, cr = CENTER_COORD
    cx = origin_x + cc * CELL_PIXELS
    cy = origin_y + cr * CELL_PIXELS
    pygame.draw.rect(surface, PALETTE["highlight"], (cx, cy, CELL_PIXELS, CELL_PIXELS))
    pygame.draw.rect(
        surface, PALETTE["grid_line"], (cx, cy, CELL_PIXELS, CELL_PIXELS), 2
    )

    # Yard slot indicators (small circles in each slot)
    for slots in YARD_SLOT_COORDS.values():
        for col, row in slots:
            x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
            pygame.draw.circle(surface, PALETTE["board_bg"], (x, y), CELL_PIXELS // 2 - 4)
            pygame.draw.circle(surface, PALETTE["grid_line"], (x, y), CELL_PIXELS // 2 - 4, 2)


def draw_token(
    surface: Any,
    token: Token,
    origin_x: int,
    origin_y: int,
    *,
    highlighted: bool = False,
) -> None:
    """Draw a single token at its current logical position."""
    import pygame

    col, row = token_grid_position(token)
    x, y = grid_to_pixel(col, row, origin_x=origin_x, origin_y=origin_y)
    radius = CELL_PIXELS // 2 - 6

    if highlighted:
        pygame.draw.circle(surface, PALETTE["highlight"], (x, y), radius + 4)
    pygame.draw.circle(surface, COLOR_FILL[token.color], (x, y), radius)
    pygame.draw.circle(surface, PALETTE["grid_line"], (x, y), radius, 2)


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
    "draw_board",
    "draw_dice",
    "draw_token",
    "hovered_token",
]

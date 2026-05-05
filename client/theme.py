"""Color palette and visual constants. Centralized so PR 4 polish doesn't
sprawl across the renderer.
"""

from __future__ import annotations

from ludo_rules import Color

PALETTE: dict[str, tuple[int, int, int]] = {
    "bg_top": (28, 24, 38),
    "bg_bottom": (10, 10, 18),
    "panel": (40, 36, 58),
    "panel_border": (90, 86, 130),
    "board_bg": (250, 244, 230),
    "board_inner": (242, 232, 210),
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
    "text_muted": (180, 180, 195),
    "highlight": (255, 215, 80),
    "accent": (250, 100, 130),
    "magic_tile": (170, 110, 220),
    "win_overlay": (10, 10, 18),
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

# Magic effects → glyph displayed on the tile.
MAGIC_GLYPHS: dict[str, str] = {
    "shield": "S",
    "double_roll": "2",
    "teleport_forward": ">",
    "swap": "X",
    "send_home": "H",
}

__all__ = ["COLOR_FILL", "HOME_COLUMN_FILL", "MAGIC_GLYPHS", "PALETTE"]

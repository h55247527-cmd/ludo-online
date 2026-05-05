"""Ludo rules engine.

A pure-Python, mode-agnostic Ludo rules engine used by both the server and
the client. Supports five gameplay modes (Classic, Quick, Magic, Master,
6-Roll) and three player configurations (1v1, 2v2, 4-player FFA).
"""

from ludo_rules.ai import GreedyAI, choose_ai_move
from ludo_rules.board import (
    HOME_COLUMN_SIZE,
    MAIN_TRACK_LENGTH,
    SAFE_SQUARES,
    color_entry_square,
    color_start_square,
)
from ludo_rules.engine import LudoEngine
from ludo_rules.state import GameState, Move, Player, Token
from ludo_rules.types import (
    Color,
    GameMode,
    MagicEffect,
    PlayerSeat,
    PlayerSetup,
    TokenLocation,
    Winner,
)

__all__ = [
    "HOME_COLUMN_SIZE",
    "MAIN_TRACK_LENGTH",
    "SAFE_SQUARES",
    "Color",
    "GameMode",
    "GameState",
    "GreedyAI",
    "LudoEngine",
    "MagicEffect",
    "Move",
    "Player",
    "PlayerSeat",
    "PlayerSetup",
    "Token",
    "TokenLocation",
    "Winner",
    "choose_ai_move",
    "color_entry_square",
    "color_start_square",
]

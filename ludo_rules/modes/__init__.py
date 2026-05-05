"""Mode-specific rule overrides.

Each mode is a small strategy object. The default behaviour lives in
:class:`BaseMode`; concrete modes override the methods they need to
customize. ``get_mode(GameMode)`` returns the singleton for a mode.
"""

from __future__ import annotations

from ludo_rules.modes.base import BaseMode
from ludo_rules.modes.classic import ClassicMode
from ludo_rules.modes.magic import MagicMode
from ludo_rules.modes.master import MasterMode
from ludo_rules.modes.quick import QuickMode
from ludo_rules.modes.six_roll import SixRollMode
from ludo_rules.types import GameMode

_MODES: dict[GameMode, BaseMode] = {
    GameMode.CLASSIC: ClassicMode(),
    GameMode.QUICK: QuickMode(),
    GameMode.MAGIC: MagicMode(),
    GameMode.MASTER: MasterMode(),
    GameMode.SIX_ROLL: SixRollMode(),
}


def get_mode(mode: GameMode) -> BaseMode:
    """Return the singleton mode strategy object for ``mode``."""
    return _MODES[mode]


__all__ = [
    "BaseMode",
    "ClassicMode",
    "MagicMode",
    "MasterMode",
    "QuickMode",
    "SixRollMode",
    "get_mode",
]

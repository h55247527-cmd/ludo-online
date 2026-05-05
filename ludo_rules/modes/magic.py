"""Magic Ludo: the board has special tiles that trigger random power-ups."""

from __future__ import annotations

import random

from ludo_rules.board import MAIN_TRACK_LENGTH, SAFE_SQUARES
from ludo_rules.modes.base import BaseMode
from ludo_rules.types import MagicEffect

DEFAULT_MAGIC_SQUARE_COUNT: int = 6


class MagicMode(BaseMode):
    """Adds magic tiles to the board that trigger effects on landing."""

    def has_magic_squares(self) -> bool:
        return True


def random_magic_layout(
    rng: random.Random | None = None,
    count: int = DEFAULT_MAGIC_SQUARE_COUNT,
) -> dict[int, str]:
    """Return a random mapping of ``{absolute_track_pos: effect_name}``.

    Avoids placing tiles on safe squares (which would conflict with capture
    immunity) and on the home column (which is private to each color).
    """
    rng = rng or random.Random()
    candidates = [i for i in range(MAIN_TRACK_LENGTH) if i not in SAFE_SQUARES]
    rng.shuffle(candidates)
    chosen = candidates[:count]
    effects = list(MagicEffect)
    return {pos: rng.choice(effects).value for pos in chosen}

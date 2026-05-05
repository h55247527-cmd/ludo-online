"""Tiny animation helpers used by the renderer.

Animations here are pure-Python time-based interpolators so they're trivial
to unit-test: each animation is a small dataclass with a ``progress`` 0..1
that maps to a visual state.
"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass, field

from ludo_rules import Color


def _ease_out_cubic(t: float) -> float:
    """Standard easing curve for movement and dice deceleration."""
    t = min(max(t, 0.0), 1.0)
    return 1.0 - (1.0 - t) ** 3


@dataclass
class DiceRollAnimation:
    """Animated dice that flickers through values and settles on ``final``."""

    final: int
    duration_ms: float = 700.0
    started_at_ms: float = 0.0
    rng: random.Random = field(default_factory=random.Random)

    def value_at(self, now_ms: float) -> int:
        """Return the dice face that should be shown at ``now_ms``."""
        if self.duration_ms <= 0:
            return self.final
        elapsed = now_ms - self.started_at_ms
        if elapsed >= self.duration_ms:
            return self.final
        # Show ~10 random faces during the roll, settling on the last 100ms.
        if elapsed >= self.duration_ms - 100:
            return self.final
        slot = int(elapsed / (self.duration_ms / 12))
        rng_seed = int(self.started_at_ms) + slot * 17
        return random.Random(rng_seed).randint(1, 6)

    def is_done(self, now_ms: float) -> bool:
        return now_ms - self.started_at_ms >= self.duration_ms


@dataclass
class TokenMoveAnimation:
    """Smoothly move a token from one (col, row) cell to another."""

    color: Color
    token_index: int
    from_cell: tuple[int, int]
    to_cell: tuple[int, int]
    duration_ms: float = 350.0
    started_at_ms: float = 0.0

    def position_at(self, now_ms: float) -> tuple[float, float]:
        if self.duration_ms <= 0:
            return float(self.to_cell[0]), float(self.to_cell[1])
        t = (now_ms - self.started_at_ms) / self.duration_ms
        eased = _ease_out_cubic(t)
        col = self.from_cell[0] + (self.to_cell[0] - self.from_cell[0]) * eased
        row = self.from_cell[1] + (self.to_cell[1] - self.from_cell[1]) * eased
        return col, row

    def is_done(self, now_ms: float) -> bool:
        return now_ms - self.started_at_ms >= self.duration_ms


@dataclass
class CaptureFlashAnimation:
    """A yellow burst centered on the captured cell."""

    cell: tuple[int, int]
    duration_ms: float = 400.0
    started_at_ms: float = 0.0

    def alpha_at(self, now_ms: float) -> float:
        if self.duration_ms <= 0:
            return 0.0
        t = (now_ms - self.started_at_ms) / self.duration_ms
        if t < 0 or t > 1:
            return 0.0
        # Quick fade in, slow fade out.
        return math.sin(min(t, 1.0) * math.pi)

    def is_done(self, now_ms: float) -> bool:
        return now_ms - self.started_at_ms >= self.duration_ms


__all__ = [
    "CaptureFlashAnimation",
    "DiceRollAnimation",
    "TokenMoveAnimation",
]

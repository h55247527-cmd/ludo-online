"""Classic Ludo: the default rules. No overrides required."""

from __future__ import annotations

from ludo_rules.modes.base import BaseMode


class ClassicMode(BaseMode):
    """Standard Ludo. Need a 6 to leave yard, roll again on 6, exact roll to finish."""

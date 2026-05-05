"""6-Roll Ludo: only sixes move tokens (no other roll has any effect)."""

from __future__ import annotations

from ludo_rules.modes.base import BaseMode


class SixRollMode(BaseMode):
    """Fast casual mode: only a 6 lets anything happen.

    A non-6 roll is simply skipped (no token may move). On a 6 the player
    chooses to either move a yard token onto the start square or move an
    existing on-track token forward by 6.
    """

    # Sixes never forfeit the turn -- chains of 6s are part of the appeal.
    SIXES_FORFEIT_TURN: int = 999_999

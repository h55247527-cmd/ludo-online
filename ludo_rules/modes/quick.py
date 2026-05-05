"""Quick Ludo: any roll releases a token from the yard."""

from __future__ import annotations

from ludo_rules.modes.base import BaseMode


class QuickMode(BaseMode):
    """Faster game flow: tokens leave the yard on any dice roll."""

    def can_leave_yard(self, dice_value: int) -> bool:
        return dice_value >= 1

    def yard_token_consumes_dice(self, dice_value: int) -> bool:
        # Rolling a 6 places token on start as before; rolling 1..5 also moves
        # the token immediately by ``dice_value - 1`` extra steps.
        return dice_value == 6

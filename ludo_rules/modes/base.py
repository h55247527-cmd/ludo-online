"""Base mode: default Classic-Ludo rules used as the strategy interface."""

from __future__ import annotations

from ludo_rules.state import GameState, Player
from ludo_rules.types import PlayerSetup, Winner


class BaseMode:
    """Base strategy object. Subclasses override only what they need."""

    #: How many consecutive sixes forfeit the turn entirely.
    SIXES_FORFEIT_TURN: int = 3

    # ---------- Movement gating ----------------------------------------

    def can_leave_yard(self, dice_value: int) -> bool:
        """Return whether ``dice_value`` allows a yard token to enter the board."""
        return dice_value == 6

    def grants_extra_turn(self, dice_value: int) -> bool:
        """Return whether the player gets another roll after rolling ``dice_value``."""
        return dice_value == 6

    def yard_token_consumes_dice(self, dice_value: int) -> bool:
        """Return whether placing a yard token consumes the dice roll.

        Classic / Magic / Master / 6-Roll: rolling 6 places token on start, dice
        is "spent" by the placement (no further movement on that 6, but you still
        roll again because of the bonus turn). Quick mode lets any roll release
        a token *and* the token also moves that many steps.
        """
        return True

    # ---------- Capture handling ---------------------------------------

    def on_capture(self, state: GameState, capturer: Player, captured_color: object) -> None:
        """Hook called immediately after a capture. Default just bumps the count."""
        capturer.captures += 1

    # ---------- Win condition ------------------------------------------

    def determine_winner(self, state: GameState) -> Winner:
        """Return the winner if the game has ended, else :attr:`Winner.NONE`.

        Default rule: first player to finish *all* tokens wins. In 2v2,
        the team is decided by the first team to finish all 8 tokens.
        """
        if state.setup is PlayerSetup.TWO_V_TWO:
            for team in (0, 1):
                if state.total_finished_for_team(team) == 8:
                    return Winner.TEAM_A if team == 0 else Winner.TEAM_B
            return Winner.NONE
        for player in state.players:
            if player.all_finished():
                return _winner_from_color(player.color.value)
        return Winner.NONE

    # ---------- Magic-only hooks (no-ops in other modes) ---------------

    def has_magic_squares(self) -> bool:
        return False


def _winner_from_color(color_value: str) -> Winner:
    return Winner(color_value)

"""Master Ludo: win by capturing all opponent tokens at least once."""

from __future__ import annotations

from ludo_rules.modes.base import BaseMode
from ludo_rules.state import GameState, Player
from ludo_rules.types import PlayerSetup, Winner


class MasterMode(BaseMode):
    """Aggressive variant: first player to capture every opponent token wins."""

    def can_leave_yard(self, dice_value: int) -> bool:
        return dice_value >= 1

    def determine_winner(self, state: GameState) -> Winner:
        # Win condition: a player has captured at least as many tokens as
        # opponents have collectively (4 per opponent player).
        if state.setup is PlayerSetup.TWO_V_TWO:
            for team in (0, 1):
                team_captures = sum(p.captures for p in state.players if p.team == team)
                opponents_total = sum(
                    len(p.tokens) for p in state.players if p.team != team
                )
                if team_captures >= opponents_total:
                    return Winner.TEAM_A if team == 0 else Winner.TEAM_B
            return Winner.NONE
        for player in state.players:
            if _has_captured_all(state, player):
                return Winner(player.color.value)
        # Fall back to the default rule too: finishing all tokens still wins.
        return super().determine_winner(state)


def _has_captured_all(state: GameState, player: Player) -> bool:
    opponents_total = sum(len(p.tokens) for p in state.opponents(player))
    return player.captures >= opponents_total

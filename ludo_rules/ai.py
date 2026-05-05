"""A simple greedy AI for filling empty seats.

The AI is intentionally lightweight -- it gives empty seats a passable
opponent so that games always finish, without trying to play optimally.
"""

from __future__ import annotations

import random

from ludo_rules.board import TOTAL_TRACK_DISTANCE
from ludo_rules.state import GameState, Move


class GreedyAI:
    """Picks moves with a simple rank: capture > finish > leave-yard > advance furthest."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    def choose(self, state: GameState, moves: list[Move]) -> Move | None:
        if not moves:
            return None
        return max(moves, key=lambda m: self._score(state, m))

    def _score(self, state: GameState, move: Move) -> tuple[int, int, int, int]:
        capture_score = 100 if move.is_capture else 0
        finish_score = 80 if move.is_finishing else 0
        leave_yard_score = 60 if move.leaves_yard else 0
        # Prefer the most-advanced token so we close out the game faster.
        advance_score = move.new_steps_from_start * 100 // TOTAL_TRACK_DISTANCE
        # Add a tiny random tiebreaker so games don't loop deterministically.
        jitter = self._rng.randint(0, 9)
        return (
            capture_score + finish_score + leave_yard_score,
            advance_score,
            jitter,
            move.token_index,
        )


def choose_ai_move(
    state: GameState, moves: list[Move], rng: random.Random | None = None
) -> Move | None:
    """Convenience function that builds a :class:`GreedyAI` and picks a move."""
    return GreedyAI(rng=rng).choose(state, moves)


__all__ = ["GreedyAI", "choose_ai_move"]

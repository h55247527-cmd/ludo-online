"""Convert mutable game-engine objects into pydantic view models for the wire."""

from __future__ import annotations

from ludo_rules import GameState, Move, Player, Token
from server.protocol import (
    GameStateView,
    MoveView,
    PlayerView,
    TokenView,
)


def token_view(token: Token) -> TokenView:
    return TokenView(
        color=token.color,
        token_index=token.token_index,
        steps_from_start=token.steps_from_start,
        shielded_until_turn=token.shielded_until_turn,
    )


def player_view(player: Player) -> PlayerView:
    return PlayerView(
        color=player.color,
        name=player.name,
        is_ai=player.is_ai,
        team=player.team,
        captures=player.captures,
        tokens=[token_view(t) for t in player.tokens],
    )


def state_view(state: GameState) -> GameStateView:
    return GameStateView(
        setup=state.setup,
        mode=state.mode,
        players=[player_view(p) for p in state.players],
        turn_number=state.turn_number,
        current_player=state.current_player.color if state.players else None,
        last_dice_roll=state.last_dice_roll,
        consecutive_sixes=state.consecutive_sixes,
        winner=state.winner,
        magic_squares=dict(state.magic_squares),
    )


def move_view(move: Move) -> MoveView:
    return MoveView(
        color=move.color,
        token_index=move.token_index,
        from_steps=move.from_steps,
        new_steps_from_start=move.new_steps_from_start,
        is_capture=move.is_capture,
        captured_color=move.captured_color,
        captured_token_index=move.captured_token_index,
        is_finishing=move.is_finishing,
        leaves_yard=move.leaves_yard,
    )

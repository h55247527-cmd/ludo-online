"""Client-side mirror of server state.

The client *never* mutates state directly via gameplay actions; instead
the server pushes ``room_state`` snapshots which we apply wholesale to
keep our local mirror in sync. This module rehydrates the JSON payloads
back into ``GameState`` / ``Token`` / ``Move`` objects so the renderer
can use the same types as the rules engine.
"""

from __future__ import annotations

from typing import Any

from ludo_rules import (
    Color,
    GameMode,
    GameState,
    Move,
    Player,
    PlayerSetup,
    Token,
    Winner,
)


def state_from_payload(payload: dict[str, Any]) -> GameState:
    """Build a ``GameState`` from a ``room_state.state`` JSON payload."""
    setup = PlayerSetup(payload["setup"])
    mode = GameMode(payload["mode"])
    players: list[Player] = []
    for p in payload["players"]:
        player = Player(
            color=Color(p["color"]),
            name=p["name"],
            is_ai=p["is_ai"],
            team=p["team"],
        )
        player.captures = p["captures"]
        for i, t in enumerate(p["tokens"]):
            tok: Token = player.tokens[i]
            tok.steps_from_start = t["steps_from_start"]
            tok.shielded_until_turn = t["shielded_until_turn"]
        players.append(player)

    state = GameState(
        setup=setup,
        mode=mode,
        players=players,
        magic_squares={int(k): v for k, v in payload.get("magic_squares", {}).items()},
    )
    state.turn_number = payload["turn_number"]
    state.last_dice_roll = payload.get("last_dice_roll")
    state.consecutive_sixes = payload.get("consecutive_sixes", 0)
    state.winner = Winner(payload.get("winner", "none"))

    current_color = payload.get("current_player")
    if current_color is not None:
        for i, p in enumerate(state.players):
            if p.color.value == current_color:
                state.current_player_index = i
                break
    return state


def move_from_payload(payload: dict[str, Any]) -> Move:
    return Move(
        color=Color(payload["color"]),
        token_index=payload["token_index"],
        from_steps=payload["from_steps"],
        new_steps_from_start=payload["new_steps_from_start"],
        is_capture=payload["is_capture"],
        captured_color=Color(payload["captured_color"]) if payload.get("captured_color") else None,
        captured_token_index=payload.get("captured_token_index"),
        is_finishing=payload["is_finishing"],
        leaves_yard=payload["leaves_yard"],
    )


__all__ = ["move_from_payload", "state_from_payload"]

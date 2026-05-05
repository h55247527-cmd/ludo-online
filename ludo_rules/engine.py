"""The main rules engine. Stateless object, mutates ``GameState`` in place."""

from __future__ import annotations

import random
from dataclasses import dataclass, field

from ludo_rules.board import (
    HOME_COLUMN_SIZE,
    MAIN_TRACK_LENGTH,
    TOTAL_TRACK_DISTANCE,
    absolute_track_position,
    is_safe_square,
)
from ludo_rules.modes import BaseMode, get_mode
from ludo_rules.modes.magic import random_magic_layout
from ludo_rules.state import GameState, Move, Player, Token, initial_state
from ludo_rules.types import (
    Color,
    GameMode,
    MagicEffect,
    PlayerSetup,
    TokenLocation,
    Winner,
)


@dataclass
class ApplyResult:
    """Information about what happened when a move was applied."""

    move: Move
    captured: list[tuple[Color, int]] = field(default_factory=list)
    finished_token: bool = False
    triggered_magic: MagicEffect | None = None
    magic_extra_steps: int = 0
    grants_extra_turn: bool = False
    game_over: bool = False
    winner: Winner = Winner.NONE


class LudoEngine:
    """Authoritative rules engine. Used by both the server and tests."""

    def __init__(self, rng: random.Random | None = None) -> None:
        self._rng = rng or random.Random()

    # ---------- Construction helpers -----------------------------------

    def new_game(
        self,
        setup: PlayerSetup,
        mode: GameMode,
        players: list[Player],
    ) -> GameState:
        """Create a fresh game in its starting state.

        Adds a Magic-mode tile layout if appropriate.
        """
        magic_squares: dict[int, str] = {}
        if mode is GameMode.MAGIC:
            magic_squares = random_magic_layout(self._rng)
        state = initial_state(setup, mode, players, magic_squares=magic_squares)
        return state

    # ---------- Dice ---------------------------------------------------

    def roll_dice(self, state: GameState, *, forced: int | None = None) -> int:
        """Roll the dice, store the result on ``state``, and return it.

        ``forced`` lets tests inject a specific roll. The roll is rejected
        if the game is already over.
        """
        if state.is_game_over():
            raise RuntimeError("cannot roll after game is over")
        value = forced if forced is not None else self._rng.randint(1, 6)
        if not 1 <= value <= 6:
            raise ValueError(f"dice value must be in [1, 6], got {value}")
        state.last_dice_roll = value
        if value == 6:
            state.consecutive_sixes += 1
        else:
            state.consecutive_sixes = 0
        return value

    # ---------- Move generation ----------------------------------------

    def legal_moves(self, state: GameState, dice_value: int) -> list[Move]:
        """Return all legal moves for the *current* player given ``dice_value``."""
        mode = get_mode(state.mode)
        player = state.current_player
        moves: list[Move] = []

        # 1. Three sixes in a row (Classic / Quick / Magic / Master) forfeits.
        if state.consecutive_sixes >= mode.SIXES_FORFEIT_TURN:
            return []

        # 2. 6-Roll mode: any non-6 forfeits the turn entirely.
        if state.mode is GameMode.SIX_ROLL and dice_value != 6:
            return []

        for token in player.tokens:
            move = self._token_move_or_none(state, mode, player, token, dice_value)
            if move is not None:
                moves.append(move)
        return moves

    def _token_move_or_none(
        self,
        state: GameState,
        mode: BaseMode,
        player: Player,
        token: Token,
        dice_value: int,
    ) -> Move | None:
        loc = token.location
        if loc is TokenLocation.FINISHED:
            return None

        if loc is TokenLocation.YARD:
            if not mode.can_leave_yard(dice_value):
                return None
            new_steps = 0 if mode.yard_token_consumes_dice(dice_value) else dice_value - 1
            return self._build_move(
                state, player, token, new_steps_from_start=new_steps, leaves_yard=True
            )

        # On-track or home-column tokens: advance by dice_value steps.
        new_steps = token.steps_from_start + dice_value
        if new_steps > TOTAL_TRACK_DISTANCE - 1:
            return None  # Overshoot beyond center; need exact roll to finish.
        return self._build_move(
            state, player, token, new_steps_from_start=new_steps, leaves_yard=False
        )

    def _build_move(
        self,
        state: GameState,
        player: Player,
        token: Token,
        *,
        new_steps_from_start: int,
        leaves_yard: bool,
    ) -> Move:
        is_finishing = new_steps_from_start == TOTAL_TRACK_DISTANCE - 1

        captured_color: Color | None = None
        captured_index: int | None = None

        if 0 <= new_steps_from_start < MAIN_TRACK_LENGTH:
            target_abs = absolute_track_position(token.color, new_steps_from_start)
            if not is_safe_square(target_abs):
                victim = self._find_capturable_opponent(state, player, target_abs)
                if victim is not None:
                    captured_color = victim.color
                    captured_index = victim.token_index

        return Move(
            color=token.color,
            token_index=token.token_index,
            from_steps=token.steps_from_start,
            new_steps_from_start=new_steps_from_start,
            is_capture=captured_color is not None,
            captured_color=captured_color,
            captured_token_index=captured_index,
            is_finishing=is_finishing,
            leaves_yard=leaves_yard,
        )

    def _find_capturable_opponent(
        self, state: GameState, mover: Player, abs_pos: int
    ) -> Token | None:
        """Return a single opponent token at ``abs_pos`` that would be captured.

        Teammates (2v2) and shielded tokens are skipped. If multiple opponents
        sit on the same (non-safe) square, only the first is captured -- the
        others are protected by being on a "block" with the captured token.
        """
        opponents = state.opponents(mover)
        for opp in opponents:
            for token in opp.tokens:
                if token.location is not TokenLocation.TRACK:
                    continue
                if token.absolute_track_position != abs_pos:
                    continue
                if token.shielded_until_turn > state.turn_number:
                    continue
                return token
        return None

    # ---------- Apply move ---------------------------------------------

    def apply_move(self, state: GameState, move: Move) -> ApplyResult:
        """Apply ``move`` to the state. Returns details of what happened."""
        mode = get_mode(state.mode)
        player = state.current_player
        if player.color is not move.color:
            raise ValueError("move color does not match current player")

        token = player.tokens[move.token_index]
        if token.steps_from_start != move.from_steps:
            raise ValueError("move from_steps does not match current token state")

        result = ApplyResult(move=move)

        # 1. Move the token.
        token.steps_from_start = move.new_steps_from_start

        # 2. Resolve capture, if any.
        if move.is_capture:
            assert move.captured_color is not None
            victim_player = state.player_by_color(move.captured_color)
            if victim_player is not None:
                victim_token = victim_player.tokens[move.captured_token_index or 0]
                victim_token.send_to_yard()
                mode.on_capture(state, player, move.captured_color)
                result.captured.append((move.captured_color, move.captured_token_index or 0))

        # 3. Mark finished if applicable.
        if token.is_finished():
            result.finished_token = True

        # 4. Magic-square trigger (Magic mode only).
        if state.mode is GameMode.MAGIC and token.location is TokenLocation.TRACK:
            abs_pos = token.absolute_track_position
            if abs_pos is not None and abs_pos in state.magic_squares:
                effect_name = state.magic_squares.pop(abs_pos)
                effect = MagicEffect(effect_name)
                result.triggered_magic = effect
                self._apply_magic_effect(state, player, token, effect, result)

        # 5. Determine extra-turn / win.
        dice_value = state.last_dice_roll or 0
        result.grants_extra_turn = (
            mode.grants_extra_turn(dice_value)
            or result.captured != []
            or result.finished_token
            or result.triggered_magic is MagicEffect.DOUBLE_ROLL
        )

        winner = mode.determine_winner(state)
        if winner is not Winner.NONE:
            state.winner = winner
            result.game_over = True
            result.winner = winner

        return result

    # ---------- Turn flow ----------------------------------------------

    def end_turn(self, state: GameState, grants_extra: bool) -> None:
        """Advance to the next player unless ``grants_extra`` is True."""
        if state.is_game_over():
            return
        state.turn_number += 1
        if grants_extra:
            return
        state.current_player_index = (state.current_player_index + 1) % len(state.players)
        state.consecutive_sixes = 0

    # ---------- Magic effect handling ----------------------------------

    def _apply_magic_effect(
        self,
        state: GameState,
        player: Player,
        token: Token,
        effect: MagicEffect,
        result: ApplyResult,
    ) -> None:
        if effect is MagicEffect.SHIELD:
            # Two full rounds of immunity.
            token.shielded_until_turn = state.turn_number + 2 * len(state.players)

        elif effect is MagicEffect.DOUBLE_ROLL:
            # Handled in apply_move via grants_extra_turn.
            pass

        elif effect is MagicEffect.TELEPORT_FORWARD:
            extra = 6
            new_steps = min(token.steps_from_start + extra, TOTAL_TRACK_DISTANCE - 1)
            actual = new_steps - token.steps_from_start
            token.steps_from_start = new_steps
            result.magic_extra_steps = actual
            if token.is_finished():
                result.finished_token = True

        elif effect is MagicEffect.SWAP:
            opp_token = self._random_opponent_track_token(state, player)
            if opp_token is not None:
                token.steps_from_start, opp_token.steps_from_start = (
                    opp_token.steps_from_start,
                    token.steps_from_start,
                )

        elif effect is MagicEffect.SEND_HOME:
            token.send_to_yard()

    def _random_opponent_track_token(
        self, state: GameState, player: Player
    ) -> Token | None:
        candidates: list[Token] = []
        for opp in state.opponents(player):
            for tok in opp.tokens:
                if tok.location is TokenLocation.TRACK:
                    candidates.append(tok)
        if not candidates:
            return None
        return self._rng.choice(candidates)


__all__ = [
    "ApplyResult",
    "HOME_COLUMN_SIZE",
    "LudoEngine",
    "MAIN_TRACK_LENGTH",
]

"""Mutable game state objects: tokens, players, moves, and the full ``GameState``."""

from __future__ import annotations

from dataclasses import dataclass, field

from ludo_rules.board import (
    MAIN_TRACK_LENGTH,
    TOTAL_TRACK_DISTANCE,
    absolute_track_position,
    color_start_square,
)
from ludo_rules.types import Color, GameMode, PlayerSetup, TokenLocation, Winner

TOKENS_PER_PLAYER: int = 4


@dataclass
class Token:
    """One of a player's four pieces.

    ``steps_from_start`` is the canonical position representation:

    * ``-1``                                — token is in the yard.
    * ``0``                                 — on its color's start square.
    * ``1 .. MAIN_TRACK_LENGTH - 1``        — on the main track.
    * ``MAIN_TRACK_LENGTH ..``
      ``MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 2`` — in the home column.
    * ``MAIN_TRACK_LENGTH + HOME_COLUMN_SIZE - 1`` — finished (in the center).
    """

    color: Color
    token_index: int  # 0..3
    steps_from_start: int = -1
    shielded_until_turn: int = -1  # Magic mode: shield expiry (turn number, exclusive)

    @property
    def location(self) -> TokenLocation:
        if self.steps_from_start < 0:
            return TokenLocation.YARD
        if self.steps_from_start < MAIN_TRACK_LENGTH:
            return TokenLocation.TRACK
        if self.steps_from_start < TOTAL_TRACK_DISTANCE - 1:
            return TokenLocation.HOME_COLUMN
        return TokenLocation.FINISHED

    @property
    def absolute_track_position(self) -> int | None:
        """Return the absolute main-track square index, or ``None`` if not on the track."""
        if self.location is not TokenLocation.TRACK:
            return None
        return absolute_track_position(self.color, self.steps_from_start)

    @property
    def home_column_index(self) -> int | None:
        """Return position within the home column (0..HOME_COLUMN_SIZE-2), or ``None``."""
        if self.location is not TokenLocation.HOME_COLUMN:
            return None
        return self.steps_from_start - MAIN_TRACK_LENGTH

    def is_finished(self) -> bool:
        return self.location is TokenLocation.FINISHED

    def is_in_yard(self) -> bool:
        return self.location is TokenLocation.YARD

    def send_to_yard(self) -> None:
        self.steps_from_start = -1
        self.shielded_until_turn = -1

    def place_on_start(self) -> None:
        self.steps_from_start = 0


@dataclass
class Player:
    """A seat at the table. ``team`` only meaningful in 2v2 setups."""

    color: Color
    name: str
    is_ai: bool = False
    team: int = 0  # 0 or 1 in 2v2; ignored otherwise
    captures: int = 0  # Used for Master mode win condition
    tokens: list[Token] = field(default_factory=list)

    def __post_init__(self) -> None:
        if not self.tokens:
            self.tokens = [Token(color=self.color, token_index=i) for i in range(TOKENS_PER_PLAYER)]

    def all_finished(self) -> bool:
        return all(t.is_finished() for t in self.tokens)

    def all_in_yard(self) -> bool:
        return all(t.is_in_yard() for t in self.tokens)

    def active_tokens(self) -> list[Token]:
        """Tokens that are out of yard and not yet finished."""
        return [t for t in self.tokens if not t.is_in_yard() and not t.is_finished()]


@dataclass(frozen=True)
class Move:
    """A legal move available to the current player.

    Either move an existing token forward by ``dice_value`` steps, or, for
    yard tokens, place it on the start square (in which case
    ``new_steps_from_start`` is ``0``).
    """

    color: Color
    token_index: int
    from_steps: int
    new_steps_from_start: int
    is_capture: bool = False
    captured_color: Color | None = None
    captured_token_index: int | None = None
    is_finishing: bool = False
    leaves_yard: bool = False


@dataclass
class GameState:
    """Full mutable game state. ``LudoEngine`` operates on instances of this."""

    setup: PlayerSetup
    mode: GameMode
    players: list[Player]
    turn_number: int = 0  # Increments after each turn ends
    current_player_index: int = 0
    last_dice_roll: int | None = None
    consecutive_sixes: int = 0
    winner: Winner = Winner.NONE
    magic_squares: dict[int, str] = field(default_factory=dict)  # absolute_pos -> effect name

    @property
    def current_player(self) -> Player:
        return self.players[self.current_player_index]

    def player_by_color(self, color: Color) -> Player | None:
        for p in self.players:
            if p.color is color:
                return p
        return None

    def teammates(self, player: Player) -> list[Player]:
        """Other players on the same team. Empty for non-2v2 setups."""
        if self.setup is not PlayerSetup.TWO_V_TWO:
            return []
        return [p for p in self.players if p is not player and p.team == player.team]

    def opponents(self, player: Player) -> list[Player]:
        """Players who are *not* on the same team (in FFA / 1v1 this is everyone else)."""
        if self.setup is PlayerSetup.TWO_V_TWO:
            return [p for p in self.players if p.team != player.team]
        return [p for p in self.players if p is not player]

    def is_game_over(self) -> bool:
        return self.winner is not Winner.NONE

    def total_finished_for_team(self, team: int) -> int:
        """Total finished tokens across both members of ``team`` (2v2 only)."""
        return sum(
            1 for p in self.players if p.team == team for t in p.tokens if t.is_finished()
        )


def initial_state(
    setup: PlayerSetup,
    mode: GameMode,
    players: list[Player],
    magic_squares: dict[int, str] | None = None,
) -> GameState:
    """Construct a fresh game state, asserting that the player list matches ``setup``."""
    expected = setup.player_count
    if len(players) != expected:
        raise ValueError(f"{setup.value} requires {expected} players, got {len(players)}")
    seen: set[Color] = set()
    for p in players:
        if p.color in seen:
            raise ValueError(f"duplicate color: {p.color}")
        seen.add(p.color)
    return GameState(
        setup=setup,
        mode=mode,
        players=players,
        magic_squares=magic_squares or {},
    )


__all__ = [
    "TOKENS_PER_PLAYER",
    "GameState",
    "Move",
    "Player",
    "Token",
    "color_start_square",  # re-exported for tests
    "initial_state",
]

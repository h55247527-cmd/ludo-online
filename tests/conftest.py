"""Shared test fixtures."""

from __future__ import annotations

import random

import pytest

from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)


@pytest.fixture
def deterministic_rng() -> random.Random:
    return random.Random(42)


@pytest.fixture
def engine(deterministic_rng: random.Random) -> LudoEngine:
    return LudoEngine(rng=deterministic_rng)


def make_player(color: Color, *, team: int = 0, is_ai: bool = False) -> Player:
    return Player(color=color, name=color.value.title(), team=team, is_ai=is_ai)


@pytest.fixture
def four_ffa_players() -> list[Player]:
    return [
        make_player(Color.RED),
        make_player(Color.GREEN),
        make_player(Color.YELLOW),
        make_player(Color.BLUE),
    ]


@pytest.fixture
def two_v_two_players() -> list[Player]:
    return [
        make_player(Color.RED, team=0),
        make_player(Color.GREEN, team=1),
        make_player(Color.YELLOW, team=0),
        make_player(Color.BLUE, team=1),
    ]


@pytest.fixture
def one_v_one_players() -> list[Player]:
    return [make_player(Color.RED), make_player(Color.GREEN)]


@pytest.fixture
def classic_4ffa(engine: LudoEngine, four_ffa_players: list[Player]):
    return engine.new_game(PlayerSetup.FOUR_FFA, GameMode.CLASSIC, four_ffa_players)

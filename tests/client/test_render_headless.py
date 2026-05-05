"""Smoke tests that invoke the pygame renderer in headless mode.

We use ``SDL_VIDEODRIVER=dummy`` so the tests work in CI without a display.
"""

from __future__ import annotations

import os

import pytest

from ludo_rules import (
    Color,
    GameMode,
    LudoEngine,
    Player,
    PlayerSetup,
)


@pytest.fixture(autouse=True)
def _headless_env(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("SDL_VIDEODRIVER", "dummy")
    monkeypatch.setenv("SDL_AUDIODRIVER", "dummy")


def test_draw_board_does_not_crash() -> None:
    import pygame

    pygame.init()
    try:
        screen = pygame.Surface((600, 600))
        from client.render import draw_board

        draw_board(screen, 0, 0)
    finally:
        pygame.quit()


def test_draw_token_does_not_crash() -> None:
    import pygame

    from client.render import draw_token
    from ludo_rules.state import Token

    pygame.init()
    try:
        screen = pygame.Surface((600, 600))
        for color in Color:
            tok = Token(color=color, token_index=0, steps_from_start=0)
            draw_token(screen, tok, 0, 0, highlighted=True)
    finally:
        pygame.quit()


def test_run_headless_with_no_server() -> None:
    """The client must render and shut down cleanly even if the server is unreachable."""
    import pygame

    if "SDL_VIDEODRIVER" not in os.environ:
        os.environ["SDL_VIDEODRIVER"] = "dummy"

    from client.game import run

    pygame.init()
    try:
        # Use a non-routable URL so the network thread fails fast; we still
        # want the main loop to render and quit after ``max_frames`` ticks.
        game = run(
            server_url="ws://127.0.0.1:0/ws",
            name="Test",
            setup="1v1",
            mode="classic",
            headless=True,
            max_frames=3,
        )
        assert isinstance(game.last_event, str)
    finally:
        pygame.quit()


def test_state_view_to_token_render_pipeline() -> None:
    """State produced by the engine renders without errors after rehydration."""
    import pygame

    engine = LudoEngine()
    players = [
        Player(color=Color.RED, name="A"),
        Player(color=Color.GREEN, name="B"),
    ]
    state = engine.new_game(PlayerSetup.ONE_V_ONE, GameMode.CLASSIC, players)

    pygame.init()
    try:
        screen = pygame.Surface((600, 600))
        from client.render import draw_board, draw_token

        draw_board(screen, 0, 0)
        for player in state.players:
            for token in player.tokens:
                draw_token(screen, token, 0, 0)
    finally:
        pygame.quit()

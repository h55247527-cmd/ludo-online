"""CLI entry point: ``python -m client``."""

from __future__ import annotations

import argparse
import sys

from client.game import run


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="ludo-online pygame client")
    parser.add_argument(
        "--server",
        default="ws://localhost:8000/ws",
        help="WebSocket URL of the server (default: %(default)s)",
    )
    parser.add_argument("--name", default="Player", help="Display name")
    parser.add_argument(
        "--setup",
        choices=("1v1", "2v2", "4ffa"),
        default="4ffa",
        help="Player configuration",
    )
    parser.add_argument(
        "--mode",
        choices=("classic", "quick", "magic", "master", "six_roll"),
        default="classic",
        help="Game mode",
    )
    parser.add_argument(
        "--room", default=None, help="Join a specific room code (default: matchmaking)"
    )
    args = parser.parse_args(argv)
    run(
        server_url=args.server,
        name=args.name,
        setup=args.setup,
        mode=args.mode,
        room_code=args.room,
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())

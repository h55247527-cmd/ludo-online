"""Room manager: room lookup, join codes, and quick-play matchmaking."""

from __future__ import annotations

import asyncio
import logging
import random
import string

from ludo_rules import GameMode, LudoEngine, PlayerSetup
from server.room import Room

logger = logging.getLogger(__name__)

JOIN_CODE_ALPHABET = string.ascii_uppercase + string.digits
JOIN_CODE_LENGTH = 6
QUICK_PLAY_TIMEOUT_SECONDS = 15.0


class RoomManager:
    """Owns the dictionary of active rooms and the matchmaking queue."""

    def __init__(self, engine_factory: type[LudoEngine] = LudoEngine) -> None:
        self._engine_factory = engine_factory
        self._rooms: dict[str, Room] = {}
        self._lock = asyncio.Lock()
        self._rng = random.Random()

    # ---------- Room lifecycle ----------------------------------------

    async def create_room(
        self,
        setup: PlayerSetup,
        mode: GameMode,
        fill_with_ai: bool,
    ) -> Room:
        async with self._lock:
            code = self._unique_code()
            room = Room(
                code=code,
                setup=setup,
                mode=mode,
                engine=self._engine_factory(),
                fill_with_ai=fill_with_ai,
            )
            self._rooms[code] = room
            logger.info("created room %s setup=%s mode=%s", code, setup.value, mode.value)
            return room

    async def find_or_create(
        self,
        setup: PlayerSetup,
        mode: GameMode,
        fill_with_ai: bool,
    ) -> Room:
        """Return an existing room with a free seat for the same setup/mode, or create one."""
        async with self._lock:
            for room in self._rooms.values():
                if room.closed or room.started:
                    continue
                if room.setup is not setup or room.mode is not mode:
                    continue
                if room.free_seat() is not None:
                    return room
            code = self._unique_code()
            room = Room(
                code=code,
                setup=setup,
                mode=mode,
                engine=self._engine_factory(),
                fill_with_ai=fill_with_ai,
            )
            self._rooms[code] = room
            logger.info("created matchmaking room %s setup=%s mode=%s", code, setup.value, mode.value)
            return room

    def get(self, code: str) -> Room | None:
        return self._rooms.get(code.upper())

    def all_rooms(self) -> list[Room]:
        return list(self._rooms.values())

    async def close_room(self, code: str) -> None:
        async with self._lock:
            room = self._rooms.pop(code.upper(), None)
            if room is not None:
                room.closed = True

    # ---------- Helpers ------------------------------------------------

    def _unique_code(self) -> str:
        while True:
            code = "".join(self._rng.choices(JOIN_CODE_ALPHABET, k=JOIN_CODE_LENGTH))
            if code not in self._rooms:
                return code

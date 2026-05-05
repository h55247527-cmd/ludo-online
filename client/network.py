"""Async WebSocket client that runs in a background thread.

The pygame loop is synchronous; we run an asyncio event loop in a daemon
thread and exchange messages with the main thread via two thread-safe
:class:`queue.Queue` instances.
"""

from __future__ import annotations

import asyncio
import contextlib
import json
import logging
import queue
import threading
from collections.abc import Iterable
from typing import Any

logger = logging.getLogger(__name__)


class NetworkClient:
    """Manage a single WebSocket connection on a background thread."""

    def __init__(self, url: str) -> None:
        self.url = url
        self._inbox: queue.Queue[dict[str, Any]] = queue.Queue()
        self._outbox: queue.Queue[dict[str, Any]] = queue.Queue()
        self._stop = threading.Event()
        self._thread: threading.Thread | None = None
        self.connected = False
        self.connection_error: str | None = None

    # ---------- Public main-thread API --------------------------------

    def start(self) -> None:
        if self._thread is not None:
            return
        self._thread = threading.Thread(target=self._run, daemon=True, name="ludo-net")
        self._thread.start()

    def stop(self) -> None:
        self._stop.set()
        # Send a sentinel so the writer wakes up.
        with contextlib.suppress(queue.Full):
            self._outbox.put_nowait({"__stop__": True})

    def send(self, payload: dict[str, Any]) -> None:
        self._outbox.put(payload)

    def drain_inbox(self) -> Iterable[dict[str, Any]]:
        """Yield every message received since the last call (non-blocking)."""
        while True:
            try:
                yield self._inbox.get_nowait()
            except queue.Empty:
                return

    # ---------- Background thread -------------------------------------

    def _run(self) -> None:
        try:
            asyncio.run(self._async_main())
        except Exception as exc:  # noqa: BLE001
            self.connection_error = str(exc)
            logger.exception("network thread crashed")

    async def _async_main(self) -> None:
        try:
            import websockets  # local import so test envs without it can still load
        except ImportError as exc:
            self.connection_error = f"`websockets` not installed: {exc}"
            return

        try:
            async with websockets.connect(self.url, max_size=2**20) as ws:
                self.connected = True
                logger.info("connected to %s", self.url)
                reader = asyncio.create_task(self._reader_loop(ws))
                writer = asyncio.create_task(self._writer_loop(ws))
                done, pending = await asyncio.wait(
                    {reader, writer}, return_when=asyncio.FIRST_COMPLETED
                )
                for task in pending:
                    task.cancel()
        except Exception as exc:  # noqa: BLE001
            self.connection_error = f"connection failed: {exc}"
            logger.warning("connect to %s failed: %s", self.url, exc)
        finally:
            self.connected = False

    async def _reader_loop(self, ws: Any) -> None:
        async for raw in ws:
            if self._stop.is_set():
                break
            try:
                payload = json.loads(raw)
            except json.JSONDecodeError:
                logger.warning("ignoring non-JSON frame: %r", raw[:80])
                continue
            self._inbox.put(payload)

    async def _writer_loop(self, ws: Any) -> None:
        loop = asyncio.get_running_loop()
        while not self._stop.is_set():
            payload = await loop.run_in_executor(None, self._outbox.get)
            if payload.get("__stop__"):
                return
            await ws.send(json.dumps(payload))

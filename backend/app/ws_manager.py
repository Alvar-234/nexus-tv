"""Conexiones WebSocket del launcher y de los celulares vinculados."""

from __future__ import annotations

import json
import logging

from fastapi import WebSocket

log = logging.getLogger(__name__)


class ConnectionManager:
    def __init__(self) -> None:
        self.launchers: set[WebSocket] = set()
        self.remotes: set[WebSocket] = set()

    async def _send(self, targets: set[WebSocket], message: dict) -> None:
        data = json.dumps(message)
        for ws in list(targets):
            try:
                await ws.send_text(data)
            except Exception:
                targets.discard(ws)

    async def send_launcher(self, message: dict) -> None:
        await self._send(self.launchers, message)

    async def broadcast(self, message: dict) -> None:
        """Difunde el estado al launcher y a todos los celulares."""
        await self._send(self.launchers, message)
        await self._send(self.remotes, message)

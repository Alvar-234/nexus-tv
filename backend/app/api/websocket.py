"""Canales en tiempo real: /ws/remote (celular) y /ws/launcher (TV)."""

from __future__ import annotations

import json
import logging
from urllib.parse import urlparse

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, status
from pydantic import ValidationError

from ..core import Services
from ..models.schemas import RemoteMessage
from .deps import LOOPBACK, launcher_origin_ok

router = APIRouter()
remote_log = logging.getLogger("nexus.remote")


def _origin_allowed(ws: WebSocket, services: Services) -> bool:
    """Acepta el mismo origen que sirve /remote o los orígenes configurados."""
    origin = ws.headers.get("origin")
    if origin is None:
        return False
    allowed = services.config.settings.server.get("allowed_origins", [])
    if origin in allowed:
        return True
    return urlparse(origin).netloc == ws.headers.get("host")


@router.websocket("/ws/remote")
async def remote_ws(ws: WebSocket, token: str | None = None) -> None:
    services: Services = ws.app.state.services
    if not _origin_allowed(ws, services):
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)  # rechaza el handshake
        return

    await ws.accept()
    session = services.pairing.validate(token)
    if session is None:
        # Se acepta y se cierra con 1008 para que el celular sepa que debe volver a vincularse.
        await ws.close(code=status.WS_1008_POLICY_VIOLATION, reason="token")
        return

    services.ws.remotes.add(ws)
    await ws.send_text(json.dumps(services.status()))
    try:
        while True:
            raw = await ws.receive_text()
            try:
                msg = RemoteMessage.model_validate_json(raw)
            except ValidationError:
                continue  # solo se aceptan los mensajes de RemoteMessage
            target = await services.input.handle_message(msg)
            if msg.action is not None:
                remote_log.info("%s -> %s desde %s (ws)", msg.action.value, target, session.device_name)
                await services.ws.broadcast(services.status())
            elif msg.text is not None:  # no se registra lo que se escribe
                remote_log.info("texto (%d caracteres) -> %s desde %s", len(msg.text), target, session.device_name)
    except WebSocketDisconnect:
        pass
    finally:
        services.ws.remotes.discard(ws)


@router.websocket("/ws/launcher")
async def launcher_ws(ws: WebSocket) -> None:
    services: Services = ws.app.state.services
    origin = ws.headers.get("origin")
    local = ws.client is not None and ws.client.host in LOOPBACK
    if not local or origin is None or not launcher_origin_ok(origin, services):
        await ws.close(code=status.WS_1008_POLICY_VIOLATION)
        return
    await ws.accept()
    services.ws.launchers.add(ws)
    await ws.send_text(json.dumps(services.status()))
    try:
        while True:
            await ws.receive_text()  # el launcher solo escucha
    except WebSocketDisconnect:
        pass
    finally:
        services.ws.launchers.discard(ws)

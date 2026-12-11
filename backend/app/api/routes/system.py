"""Estado, entrada normalizada, retorno al launcher y configuración."""

from __future__ import annotations

import asyncio
import logging

from fastapi import APIRouter, Depends, HTTPException, status

from ...core import Services
from ...models import Action
from ...models.schemas import RemoteMessage, VolumeRequest
from ...services.pairing_service import Session
from ...services.volume_service import VolumeUnavailable
from ..deps import get_services, require_token

router = APIRouter(prefix="/api", tags=["system"])
remote_log = logging.getLogger("nexus.remote")


@router.get("/status", dependencies=[Depends(require_token)])
async def get_status(services: Services = Depends(get_services)) -> dict:
    return await asyncio.to_thread(services.status)


@router.post("/system/home")
async def go_home(
    services: Services = Depends(get_services),
    session: Session | None = Depends(require_token),
) -> dict:
    await services.input.handle(Action.HOME)
    remote_log.info("home desde %s", session.device_name if session else "local")
    await services.ws.broadcast(await asyncio.to_thread(services.status))
    return {"ok": True}


@router.post("/system/volume")
async def set_volume(
    body: VolumeRequest,
    services: Services = Depends(get_services),
    session: Session | None = Depends(require_token),
) -> dict:
    """Volumen del sistema (decisión D5): `{level}`, `{delta}` o `{muted}`."""
    vol = services.volume
    try:
        if body.level is not None:
            state = await asyncio.to_thread(vol.set_level, body.level)
        elif body.delta is not None:
            state = await asyncio.to_thread(vol.change, body.delta)
        elif body.muted is not None:
            state = await asyncio.to_thread(vol.set_muted, body.muted)
        else:
            raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Indica level, delta o muted")
    except VolumeUnavailable as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e))
    remote_log.info("volumen %s desde %s", state.level, session.device_name if session else "local")
    await services.ws.broadcast(await asyncio.to_thread(services.status))
    return state.as_dict()


@router.post("/input")
async def send_input(
    body: RemoteMessage,
    services: Services = Depends(get_services),
    session: Session | None = Depends(require_token),
) -> dict:
    """Acción normalizada o, en la app en primer plano, puntero, clic, scroll, texto o borrar."""
    target = await services.input.handle_message(body)
    who = session.device_name if session else "local"
    if body.action is not None:
        remote_log.info("%s -> %s desde %s", body.action.value, target, who)
        return {"action": body.action.value, "target": target}
    if body.text is not None:
        remote_log.info("texto (%d caracteres) -> %s desde %s", len(body.text), target, who)
    return {"target": target}


@router.get("/settings", dependencies=[Depends(require_token)])
def get_settings(services: Services = Depends(get_services)) -> dict:
    s = services.config.settings
    # No se expone la configuración interna (rutas de Edge, pipe de MPV...).
    return {"hotkey": s.hotkey, "ui": s.ui, "pairing": s.pairing, "volume": services.volume.try_get()}

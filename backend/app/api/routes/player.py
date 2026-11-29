"""Control del reproductor MPV (v0.4). Los medios se identifican por ID."""

from __future__ import annotations

import asyncio

from fastapi import APIRouter, Depends, HTTPException, status

from ...core import Services
from ...models.schemas import PlayRequest, SeekRequest, VolumeRequest
from ...services.jellyfin_service import JellyfinNotConfigured
from ..deps import get_services, require_token

router = APIRouter(prefix="/api/player", tags=["player"], dependencies=[Depends(require_token)])


@router.post("/play")
async def play(body: PlayRequest, services: Services = Depends(get_services)) -> dict:
    try:
        url = services.jellyfin.stream_url(body.media_id)
    except JellyfinNotConfigured as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e))
    await asyncio.to_thread(services.mpv.play, url, body.media_id)
    await services.ws.broadcast(services.status())
    return {"playing": body.media_id}


@router.post("/pause")
async def pause(services: Services = Depends(get_services)) -> dict:
    await asyncio.to_thread(services.mpv.toggle_pause)
    return {"ok": True}


@router.post("/stop")
async def stop(services: Services = Depends(get_services)) -> dict:
    await asyncio.to_thread(services.mpv.stop)
    await services.ws.broadcast(services.status())
    return {"ok": True}


@router.post("/seek")
async def seek(body: SeekRequest, services: Services = Depends(get_services)) -> dict:
    await asyncio.to_thread(services.mpv.seek, body.seconds, body.relative)
    return {"ok": True}


@router.post("/volume")
async def volume(body: VolumeRequest, services: Services = Depends(get_services)) -> dict:
    if body.level is not None:
        await asyncio.to_thread(services.mpv.set_volume, body.level)
    elif body.delta is not None:
        await asyncio.to_thread(services.mpv.add_volume, body.delta)
    else:
        raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Indica level o delta")
    return {"ok": True}

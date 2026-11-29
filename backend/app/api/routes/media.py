"""Biblioteca de Jellyfin (v0.4)."""

from __future__ import annotations

import httpx
from fastapi import APIRouter, Depends, HTTPException, status

from ...core import Services
from ...services.jellyfin_service import JellyfinNotConfigured
from ..deps import get_services, require_token

router = APIRouter(prefix="/api/media", tags=["media"], dependencies=[Depends(require_token)])


@router.get("")
async def list_media(parent_id: str | None = None, services: Services = Depends(get_services)) -> list[dict]:
    try:
        return await services.jellyfin.list_items(parent_id)
    except JellyfinNotConfigured as e:
        raise HTTPException(status.HTTP_503_SERVICE_UNAVAILABLE, str(e))
    except httpx.HTTPError:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "Jellyfin no responde")

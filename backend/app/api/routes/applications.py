"""Aplicaciones registradas: listar, abrir (o enfocar) y cerrar. Solo por ID."""

from __future__ import annotations

import asyncio
import re

from fastapi import APIRouter, Depends, HTTPException, status

from ...core import Services
from ...models import APP_ID_PATTERN, ApplicationPublic
from ...services.app_manager import UnknownApplication
from ..deps import get_services, require_token

router = APIRouter(prefix="/api/applications", tags=["applications"], dependencies=[Depends(require_token)])
_ID = re.compile(APP_ID_PATTERN)


def _registered(app_id: str, services: Services) -> str:
    if not _ID.match(app_id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aplicación no registrada")
    try:
        services.apps.get(app_id)
    except UnknownApplication:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aplicación no registrada")
    return app_id


@router.get("", response_model=list[ApplicationPublic])
def list_applications(services: Services = Depends(get_services)) -> list[ApplicationPublic]:
    return [ApplicationPublic.model_validate(a.model_dump()) for a in services.apps.applications]


@router.post("/{app_id}/launch")
async def launch_application(app_id: str, services: Services = Depends(get_services)) -> dict:
    app = await asyncio.to_thread(services.apps.launch, _registered(app_id, services))
    await services.ws.broadcast(await asyncio.to_thread(services.status))
    return {"launched": app.id}


@router.post("/{app_id}/close")
async def close_application(app_id: str, services: Services = Depends(get_services)) -> dict:
    await asyncio.to_thread(services.apps.close, _registered(app_id, services))
    await services.ws.broadcast(await asyncio.to_thread(services.status))
    return {"closed": app_id}

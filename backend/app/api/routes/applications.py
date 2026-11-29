from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, status

from ...core import Services
from ...models import Application
from ...services.app_manager import UnknownApplication
from ..deps import get_services, require_token

router = APIRouter(prefix="/api/applications", tags=["applications"], dependencies=[Depends(require_token)])


@router.get("", response_model=list[Application])
def list_applications(services: Services = Depends(get_services)) -> list[Application]:
    return services.apps.applications


@router.post("/{app_id}/launch")
async def launch_application(app_id: str, services: Services = Depends(get_services)) -> dict:
    try:
        app = services.apps.launch(app_id)
    except UnknownApplication:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Aplicación no registrada")
    await services.ws.broadcast(services.status())
    return {"launched": app.id}

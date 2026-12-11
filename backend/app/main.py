"""Punto de entrada del backend de NEXUS TV.

Ejecutar desde la raíz del repositorio:
    uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
"""

from __future__ import annotations

import asyncio
import contextlib
import logging
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from .api.routes import routers
from .api.websocket import router as ws_router
from .config import ROOT_DIR, get_config
from .core import Services, build_services, setup_logging

REMOTE_DIR = ROOT_DIR / "remote" / "src"
LAUNCHER_DIR = ROOT_DIR / "frontend" / "dist"
STATUS_INTERVAL = 1.0
log = logging.getLogger(__name__)


async def watch_status(services: Services) -> None:
    """Difunde el estado cuando cambia por fuera de la API: el atajo global,
    una app cerrada con Alt+F4, el volumen cambiado desde Windows..."""
    last: dict | None = None
    while True:
        try:
            current = await asyncio.to_thread(services.status)
            if current != last:
                last = current
                await services.ws.broadcast(current)
        except Exception:
            log.exception("Error al vigilar el estado")
        await asyncio.sleep(STATUS_INTERVAL)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    setup_logging()
    services = build_services()
    app.state.services = services
    services.hotkey.start()
    watcher = asyncio.create_task(watch_status(services))
    try:
        yield
    finally:
        watcher.cancel()
        with contextlib.suppress(asyncio.CancelledError):
            await watcher
        services.hotkey.stop()
        services.mpv.stop()
        services.volume.close()


app = FastAPI(title="NEXUS TV", version="0.1.0", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_config().settings.server.get("allowed_origins", []),
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["Authorization", "Content-Type"],
)

for router in routers:
    app.include_router(router)
app.include_router(ws_router)

# El control remoto lo sirve el propio backend: el celular abre http://<ip>:8000/remote/
if REMOTE_DIR.exists():
    app.mount("/remote", StaticFiles(directory=REMOTE_DIR, html=True), name="remote")

# El launcher compilado (npm run build) se sirve en la raíz; en desarrollo se usa Vite.
if LAUNCHER_DIR.exists():
    app.mount("/", StaticFiles(directory=LAUNCHER_DIR, html=True), name="launcher")

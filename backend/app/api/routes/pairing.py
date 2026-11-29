"""Vinculación del celular: el TV muestra QR + PIN; el celular envía el PIN."""

from __future__ import annotations

import logging
import socket

from fastapi import APIRouter, Depends, HTTPException, Request, status

from ...core import Services
from ...models.schemas import PairingRequest, PairingResponse
from ...services.pairing_service import InvalidPin, PairingLocked
from ..deps import get_services, require_local

router = APIRouter(prefix="/api/pairing", tags=["pairing"])
log = logging.getLogger("nexus.remote")


def local_ip() -> str:
    """IP de la laptop en la red local (no envía paquetes)."""
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        try:
            s.connect(("10.255.255.255", 1))
            return s.getsockname()[0]
        except OSError:
            return "127.0.0.1"


def qr_svg(data: str) -> str:
    import qrcode
    import qrcode.image.svg

    img = qrcode.make(data, image_factory=qrcode.image.svg.SvgPathImage)
    return img.to_string(encoding="unicode")


@router.post("", response_model=PairingResponse)
def pair(body: PairingRequest, request: Request, services: Services = Depends(get_services)) -> PairingResponse:
    client = request.client.host if request.client else "?"
    try:
        token = services.pairing.pair(body.pin, body.device_name)
    except PairingLocked:
        raise HTTPException(status.HTTP_429_TOO_MANY_REQUESTS, "Demasiados intentos; espera unos minutos")
    except InvalidPin:
        log.info("PIN incorrecto desde %s", client)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "PIN incorrecto o caducado")
    log.info("Dispositivo vinculado: %s (%s)", body.device_name, client)
    return PairingResponse(token=token)


@router.post("/start", dependencies=[Depends(require_local)])
def start_pairing(services: Services = Depends(get_services)) -> dict:
    """Genera un PIN nuevo y el QR con la URL del control remoto."""
    pin, ttl = services.pairing.new_pin()
    port = services.config.settings.server.get("port", 8000)
    url = f"http://{local_ip()}:{port}/remote/"
    return {"pin": pin, "expires_in": ttl, "url": url, "qr_svg": qr_svg(url)}


@router.get("/sessions", dependencies=[Depends(require_local)])
def list_sessions(services: Services = Depends(get_services)) -> list[dict]:
    return [
        {"id": s.token[:8], "device_name": s.device_name, "created_at": s.created_at} for s in services.pairing.sessions
    ]


@router.delete("/sessions/{session_id}", dependencies=[Depends(require_local)])
def revoke_session(session_id: str, services: Services = Depends(get_services)) -> dict:
    for s in services.pairing.sessions:
        if s.token.startswith(session_id):
            services.pairing.revoke(s.token)
            return {"revoked": True}
    raise HTTPException(status.HTTP_404_NOT_FOUND, "Sesión no encontrada")

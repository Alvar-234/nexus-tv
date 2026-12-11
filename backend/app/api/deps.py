"""Dependencias comunes: acceso a servicios y autenticación (sección 12).

- El celular necesita el token emitido tras validar el PIN.
- El launcher corre en la misma laptop y llega desde 127.0.0.1, pero eso no basta:
  cualquier página abierta en Edge también sale desde 127.0.0.1. Una petición de
  loopback queda exenta de token solo si no trae cabecera Origin (herramientas
  locales) o si su Origin es el del launcher; con otro Origin se responde 403.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from ..core import Services, launcher_origins
from ..services.pairing_service import Session

LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def get_services(request: Request) -> Services:
    return request.app.state.services


def is_loopback(request: Request) -> bool:
    return request.client is not None and request.client.host in LOOPBACK


def launcher_origin_ok(origin: str | None, services: Services) -> bool:
    return origin is None or origin in launcher_origins(services.config)


def bearer_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def _local_launcher(request: Request, services: Services) -> bool:
    if not is_loopback(request):
        return False
    if not launcher_origin_ok(request.headers.get("origin"), services):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Origen no permitido")
    return True


def require_token(request: Request, services: Services = Depends(get_services)) -> Session | None:
    if _local_launcher(request, services):
        return None
    session = services.pairing.validate(bearer_token(request))
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token de sesión inválido")
    return session


def require_local(request: Request, services: Services = Depends(get_services)) -> None:
    """Solo el propio equipo (el launcher en el TV) puede llamar a la ruta."""
    if not _local_launcher(request, services):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo disponible desde el equipo local")

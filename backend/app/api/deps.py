"""Dependencias comunes: acceso a servicios y autenticación por token.

El launcher corre en la misma laptop y se conecta desde 127.0.0.1, así que
las peticiones de loopback se consideran de confianza. Cualquier otro cliente
(el celular) necesita el token emitido tras validar el PIN.
"""

from __future__ import annotations

from fastapi import Depends, HTTPException, Request, status

from ..core import Services
from ..services.pairing_service import Session

LOOPBACK = {"127.0.0.1", "::1", "localhost"}


def get_services(request: Request) -> Services:
    return request.app.state.services


def is_loopback(request: Request) -> bool:
    return request.client is not None and request.client.host in LOOPBACK


def bearer_token(request: Request) -> str | None:
    auth = request.headers.get("authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    return None


def require_token(request: Request, services: Services = Depends(get_services)) -> Session | None:
    if is_loopback(request):
        return None
    session = services.pairing.validate(bearer_token(request))
    if session is None:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token de sesión inválido")
    return session


def require_local(request: Request) -> None:
    """Solo el propio equipo (el launcher en el TV) puede llamar a la ruta."""
    if not is_loopback(request):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Solo disponible desde el equipo local")

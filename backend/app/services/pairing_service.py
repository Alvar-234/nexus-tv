"""Vinculación del celular por QR, PIN y token (secciones 7.4 y 12)."""

from __future__ import annotations

import secrets
import time
from dataclasses import dataclass, field


class PairingLocked(Exception):
    pass


class InvalidPin(Exception):
    pass


@dataclass
class Session:
    token: str
    device_name: str
    created_at: float = field(default_factory=time.time)


class PairingService:
    def __init__(self, pin_ttl: int = 120, max_attempts: int = 5, lockout: int = 300) -> None:
        self._pin_ttl = pin_ttl
        self._max_attempts = max_attempts
        self._lockout = lockout
        self._pin: str | None = None
        self._pin_expires = 0.0
        self._attempts = 0
        self._locked_until = 0.0
        self._sessions: dict[str, Session] = {}

    def new_pin(self) -> tuple[str, int]:
        """Genera un PIN de 6 dígitos que caduca en pin_ttl segundos."""
        self._pin = f"{secrets.randbelow(1_000_000):06d}"
        self._pin_expires = time.time() + self._pin_ttl
        self._attempts = 0
        return self._pin, self._pin_ttl

    def pair(self, pin: str, device_name: str) -> str:
        now = time.time()
        if now < self._locked_until:
            raise PairingLocked()
        valid = self._pin is not None and now <= self._pin_expires and secrets.compare_digest(pin, self._pin)
        if not valid:
            self._attempts += 1
            if self._attempts >= self._max_attempts:
                self._locked_until = now + self._lockout
                self._pin = None
            raise InvalidPin()
        self._pin = None  # un PIN sirve una sola vez
        token = secrets.token_urlsafe(32)
        self._sessions[token] = Session(token, device_name)
        return token

    def validate(self, token: str | None) -> Session | None:
        if not token:
            return None
        return self._sessions.get(token)

    def revoke(self, token: str) -> None:
        self._sessions.pop(token, None)

    @property
    def sessions(self) -> list[Session]:
        return list(self._sessions.values())

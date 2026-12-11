from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from .actions import Action

APP_ID_PATTERN = r"^[a-z0-9_-]{1,32}$"


class Application(BaseModel):
    """Entrada del registro (config.json). Solo se edita a mano, nunca por la API."""

    id: str = Field(pattern=APP_ID_PATTERN)
    name: str
    type: Literal["web", "streaming", "music", "native"]
    url: str = Field(pattern=r"^https://")
    browser: Literal["edge"] = "edge"
    # El kiosco es solo para el launcher (decisión D3); las apps usan --app.
    mode: Literal["app", "external"] = "app"
    color: str | None = Field(default=None, pattern=r"^#[0-9a-fA-F]{6}$")
    enabled: bool = True


class ApplicationPublic(BaseModel):
    """Lo que ven los clientes: sin URL ni detalles de cómo se abre."""

    id: str
    name: str
    type: str
    color: str | None = None


class Settings(BaseModel):
    server: dict = {}
    edge: dict = {}
    hotkey: dict = {}
    pairing: dict = {}
    mpv: dict = {}
    jellyfin: dict = {}
    ui: dict = {}


class AppConfig(BaseModel):
    applications: list[Application] = []
    settings: Settings = Settings()


class InputRequest(BaseModel):
    action: Action


class Pointer(BaseModel):
    dx: int = Field(ge=-400, le=400)
    dy: int = Field(ge=-400, le=400)


class RemoteMessage(BaseModel):
    """Un mensaje del control remoto: exactamente uno de estos campos (decisión D13).

    - action: una de las diez acciones normalizadas.
    - pointer / click / scroll: modo touchpad, solo dentro de la app en primer plano.
    - text / key: escribir (p. ej. para buscar), solo en la app en primer plano.
      El texto se escribe como caracteres, sin modificadores: no puede disparar atajos.
    """

    model_config = ConfigDict(extra="forbid")

    action: Action | None = None
    pointer: Pointer | None = None
    click: Literal["left"] | None = None
    scroll: int | None = Field(default=None, ge=-10, le=10)
    text: str | None = Field(default=None, min_length=1, max_length=64)
    key: Literal["backspace"] | None = None

    @model_validator(mode="after")
    def exactly_one(self) -> RemoteMessage:
        given = [name for name in type(self).model_fields if getattr(self, name) is not None]
        if len(given) != 1:
            raise ValueError("Envía exactamente un campo")
        if self.text is not None and not self.text.isprintable():
            raise ValueError("Solo texto imprimible")
        return self


class PairingRequest(BaseModel):
    pin: str = Field(pattern=r"^\d{6}$")
    device_name: str = Field(default="celular", max_length=40)


class PairingResponse(BaseModel):
    token: str


class PlayRequest(BaseModel):
    media_id: str = Field(pattern=r"^[A-Za-z0-9-]+$")


class SeekRequest(BaseModel):
    seconds: float
    relative: bool = True


class VolumeRequest(BaseModel):
    level: int | None = Field(default=None, ge=0, le=100)
    delta: int | None = Field(default=None, ge=-100, le=100)
    muted: bool | None = None

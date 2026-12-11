from typing import Literal

from pydantic import BaseModel, Field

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

from typing import Literal

from pydantic import BaseModel, Field

from .actions import Action


class Application(BaseModel):
    id: str = Field(pattern=r"^[a-z0-9_-]+$")
    name: str
    type: Literal["web", "streaming", "native"]
    url: str
    browser: Literal["edge"] = "edge"
    mode: Literal["app", "kiosk", "external"] = "app"
    icon: str | None = None
    enabled: bool = True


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

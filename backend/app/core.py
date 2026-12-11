"""Contenedor de servicios compartidos por rutas, WebSocket y atajo global."""

from __future__ import annotations

import logging
import re
from dataclasses import dataclass

from .config import LOG_DIR, get_config
from .models import Action, AppConfig
from .services.app_manager import AppManager
from .services.hotkey_service import HotkeyService
from .services.input_manager import InputManager
from .services.jellyfin_service import JellyfinService
from .services.mpv_service import MpvService
from .services.pairing_service import PairingService
from .services.volume_service import VolumeService
from .ws_manager import ConnectionManager


@dataclass
class Services:
    config: AppConfig
    apps: AppManager
    mpv: MpvService
    jellyfin: JellyfinService
    pairing: PairingService
    ws: ConnectionManager
    input: InputManager
    hotkey: HotkeyService
    volume: VolumeService

    def status(self) -> dict:
        return {
            "type": "status",
            "active_app": self.apps.active_app_id,
            "open_apps": self.apps.open_apps,
            "volume": self.volume.try_get(),
            "player": {
                "active": self.mpv.is_active,
                "media_id": self.mpv.current_media_id,
            },
        }


def build_services() -> Services:
    config = get_config()
    s = config.settings
    ws = ConnectionManager()
    apps = AppManager(config)
    volume = VolumeService()
    mpv = MpvService(**{k: v for k, v in s.mpv.items() if k in {"path", "ipc_pipe", "hwdec"}})
    jellyfin = JellyfinService(
        s.jellyfin.get("url", "http://localhost:8096"), s.jellyfin.get("api_key_env", "JELLYFIN_API_KEY")
    )
    pairing = PairingService(
        pin_ttl=s.pairing.get("pin_ttl_seconds", 120),
        max_attempts=s.pairing.get("max_attempts", 5),
        lockout=s.pairing.get("lockout_seconds", 300),
    )

    async def to_launcher(action: Action) -> None:
        await ws.send_launcher({"type": "input", "action": action.value})

    input_manager = InputManager(apps, mpv, volume, to_launcher)
    hotkey = HotkeyService(
        modifiers=s.hotkey.get("modifiers", ["ctrl", "alt"]),
        key=s.hotkey.get("key", "h"),
        on_trigger=apps.go_home,
    )
    return Services(config, apps, mpv, jellyfin, pairing, ws, input_manager, hotkey, volume)


def launcher_origins(config: AppConfig) -> set[str]:
    """Orígenes del launcher: el propio backend y, en desarrollo, Vite."""
    port = config.settings.server.get("port", 8000)
    return {f"http://localhost:{port}", f"http://127.0.0.1:{port}", *config.settings.server.get("allowed_origins", [])}


_TOKEN = re.compile(r"(token=)[^&\s\"']+")


def _redact_tokens(record: logging.LogRecord) -> bool:
    """Borra el token de /ws/remote?token=... antes de escribir el registro."""
    record.msg = _TOKEN.sub(r"\1***", str(record.msg))
    if record.args:
        record.args = tuple(_TOKEN.sub(r"\1***", a) if isinstance(a, str) else a for a in record.args)
    return True


def setup_logging() -> None:
    LOG_DIR.mkdir(parents=True, exist_ok=True)
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.StreamHandler(),
            logging.FileHandler(LOG_DIR / "backend.log", encoding="utf-8"),
        ],
    )
    # Registro de cada petición HTTP (quién llamó y con qué resultado), sin tokens.
    access = logging.FileHandler(LOG_DIR / "access.log", encoding="utf-8")
    access.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    access.addFilter(_redact_tokens)
    logging.getLogger("uvicorn.access").addHandler(access)

    remote = logging.getLogger("nexus.remote")
    handler = logging.FileHandler(LOG_DIR / "remote.log", encoding="utf-8")
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    remote.addHandler(handler)

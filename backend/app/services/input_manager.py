"""Input Manager (sección 7.1).

Normaliza teclado, mando y celular en un conjunto fijo de acciones y decide
el destino: el volumen del sistema, MPV, el launcher o la aplicación externa
(a la que se le inyecta la tecla con SendInput).
"""

from __future__ import annotations

import asyncio
import logging
from collections.abc import Awaitable, Callable

from ..models import Action
from . import win32_input, window_service
from .app_manager import AppManager
from .mpv_service import MpvService
from .volume_service import STEP, VolumeService, VolumeUnavailable

log = logging.getLogger(__name__)

# Acción normalizada -> tecla para aplicaciones externas (Edge, etc.).
KEY_FOR_ACTION: dict[Action, str] = {
    Action.UP: "up",
    Action.DOWN: "down",
    Action.LEFT: "left",
    Action.RIGHT: "right",
    Action.SELECT: "enter",
    Action.BACK: "escape",
    Action.PLAY_PAUSE: "space",
}

LauncherSink = Callable[[Action], Awaitable[None]]


class InputManager:
    def __init__(self, apps: AppManager, mpv: MpvService, volume: VolumeService, to_launcher: LauncherSink) -> None:
        self._apps = apps
        self._mpv = mpv
        self._volume = volume
        self._to_launcher = to_launcher

    async def handle(self, action: Action) -> str:
        """Ejecuta la acción y devuelve el destino que la recibió."""
        if action is Action.HOME:
            await asyncio.to_thread(self._apps.go_home)
            return "home"

        if action in (Action.VOL_UP, Action.VOL_DOWN):
            try:
                await asyncio.to_thread(self._volume.change, STEP if action is Action.VOL_UP else -STEP)
            except VolumeUnavailable:
                log.warning("Sin volumen del sistema")
            return "volume"

        if self._mpv.is_active:
            await self._mpv.handle_action(action)
            return "mpv"

        if not window_service.IS_WINDOWS or self._apps.launcher.is_focused():
            await self._to_launcher(action)
            return "launcher"

        win32_input.press_key(KEY_FOR_ACTION[action])
        return "external"

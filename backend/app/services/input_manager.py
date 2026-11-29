"""Input Manager (sección 7.1).

Normaliza teclado, mando y celular en un conjunto fijo de acciones y decide
el destino según qué está en primer plano: el launcher, MPV o la aplicación
externa (a la que se le inyecta la tecla con SendInput).
"""

from __future__ import annotations

import logging
from collections.abc import Awaitable, Callable

from ..models import Action
from . import win32_input, window_service
from .app_manager import AppManager
from .mpv_service import MpvService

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
    Action.VOL_UP: "volume_up",
    Action.VOL_DOWN: "volume_down",
}

LauncherSink = Callable[[Action], Awaitable[None]]


class InputManager:
    def __init__(self, apps: AppManager, mpv: MpvService, to_launcher: LauncherSink) -> None:
        self._apps = apps
        self._mpv = mpv
        self._to_launcher = to_launcher

    async def handle(self, action: Action) -> str:
        """Ejecuta la acción y devuelve el destino que la recibió."""
        if action is Action.HOME:
            self._apps.go_home()
            return "home"

        if self._mpv.is_active:
            await self._mpv.handle_action(action)
            return "mpv"

        if not window_service.IS_WINDOWS or window_service.is_launcher_focused():
            await self._to_launcher(action)
            return "launcher"

        win32_input.press_key(KEY_FOR_ACTION[action])
        return "external"

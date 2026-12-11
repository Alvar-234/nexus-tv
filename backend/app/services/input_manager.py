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
from ..models.schemas import RemoteMessage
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
    # Atrás = página anterior del navegador; reproducir/pausar = tecla multimedia, que
    # funciona aunque el foco no esté en el video (decisión D13).
    Action.BACK: "browser_back",
    Action.PLAY_PAUSE: "media_play_pause",
}

POINTER_SPEED = 1.5  # px de pantalla por px del touchpad del celular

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

    async def handle_message(self, msg: RemoteMessage) -> str:
        """Mensaje del control remoto: una acción o, en la app en primer plano, puntero y texto."""
        if msg.action is not None:
            return await self.handle(msg.action)
        return await asyncio.to_thread(self._app_input, msg)

    def _app_input(self, msg: RemoteMessage) -> str:
        # Puntero y texto solo van a una app de NEXUS TV en primer plano: nunca al
        # escritorio, a otra aplicación ni a un cuadro de Windows.
        hwnd = self._apps.active_hwnd
        rect = window_service.window_rect(hwnd) if hwnd else None
        if rect is None:
            return "ignored"
        left, top, right, bottom = rect
        if msg.pointer is not None:
            x, y = win32_input.cursor_pos()
            if not (left <= x < right and top <= y < bottom):
                x, y = (left + right) // 2, (top + bottom) // 2  # entra por el centro de la app
            x = min(max(x + round(msg.pointer.dx * POINTER_SPEED), left), right - 1)
            y = min(max(y + round(msg.pointer.dy * POINTER_SPEED), top), bottom - 1)
            win32_input.set_cursor(x, y)
        elif msg.click is not None:
            x, y = win32_input.cursor_pos()
            if not (left <= x < right and top <= y < bottom):
                return "ignored"
            win32_input.click()
        elif msg.scroll is not None:
            win32_input.scroll(msg.scroll)
        elif msg.text is not None:
            win32_input.type_text(msg.text)
        elif msg.key is not None:
            win32_input.press_key(msg.key)
        return "external"

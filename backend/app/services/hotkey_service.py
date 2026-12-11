"""Atajo global para volver al launcher (sección 7.2).

Registra la combinación con RegisterHotKey en un hilo propio que mantiene el
bucle de mensajes de Windows. Por defecto: Ctrl + Alt + H (validado en spikes/05).
"""

from __future__ import annotations

import ctypes
import logging
import sys
import threading
from collections.abc import Callable
from ctypes import wintypes

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"

MOD = {"alt": 0x0001, "ctrl": 0x0002, "shift": 0x0004, "win": 0x0008}
MOD_NOREPEAT = 0x4000
VK_BY_NAME = {"home": 0x24, "end": 0x23, "f12": 0x7B, "escape": 0x1B}
VK_BY_NAME |= {chr(c).lower(): c for c in range(ord("A"), ord("Z") + 1)}  # letras: VK = ASCII en mayúscula
WM_HOTKEY = 0x0312
WM_QUIT = 0x0012
HOTKEY_ID = 1


class HotkeyService:
    def __init__(self, modifiers: list[str], key: str, on_trigger: Callable[[], None]) -> None:
        self._mods = sum(MOD[m] for m in modifiers) | MOD_NOREPEAT
        self._vk = VK_BY_NAME[key]
        self._on_trigger = on_trigger
        self._thread: threading.Thread | None = None
        self._thread_id: int | None = None

    def start(self) -> None:
        if not IS_WINDOWS:
            log.info("Atajo global desactivado: no es Windows")
            return
        self._thread = threading.Thread(target=self._run, name="hotkey", daemon=True)
        self._thread.start()

    def stop(self) -> None:
        if IS_WINDOWS and self._thread_id is not None:
            ctypes.windll.user32.PostThreadMessageW(self._thread_id, WM_QUIT, 0, 0)

    def _run(self) -> None:
        user32 = ctypes.windll.user32
        self._thread_id = ctypes.windll.kernel32.GetCurrentThreadId()
        if not user32.RegisterHotKey(None, HOTKEY_ID, self._mods, self._vk):
            log.error("No se pudo registrar el atajo global (¿ya lo usa otra aplicación?)")
            return
        log.info("Atajo global registrado")
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
                    try:
                        self._on_trigger()
                    except Exception:
                        log.exception("Error al ejecutar el atajo global")
        finally:
            user32.UnregisterHotKey(None, HOTKEY_ID)

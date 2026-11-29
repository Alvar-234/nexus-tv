"""Foco y ventanas (Win32). Uno de los tres módulos que dependen de Windows."""

from __future__ import annotations

import logging
import sys
from dataclasses import dataclass

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"
if IS_WINDOWS:
    import win32con
    import win32gui
    import win32process

LAUNCHER_TITLE = "NEXUS TV"


@dataclass
class WindowInfo:
    hwnd: int
    title: str
    pid: int


def foreground_window() -> WindowInfo | None:
    if not IS_WINDOWS:
        return None
    hwnd = win32gui.GetForegroundWindow()
    if not hwnd:
        return None
    _, pid = win32process.GetWindowThreadProcessId(hwnd)
    return WindowInfo(hwnd=hwnd, title=win32gui.GetWindowText(hwnd), pid=pid)


def find_window(title_contains: str) -> WindowInfo | None:
    if not IS_WINDOWS:
        return None
    found: list[WindowInfo] = []

    def _cb(hwnd: int, _: object) -> bool:
        if win32gui.IsWindowVisible(hwnd):
            title = win32gui.GetWindowText(hwnd)
            if title_contains in title:
                _, pid = win32process.GetWindowThreadProcessId(hwnd)
                found.append(WindowInfo(hwnd, title, pid))
        return True

    win32gui.EnumWindows(_cb, None)
    return found[0] if found else None


def is_launcher_focused() -> bool:
    win = foreground_window()
    return win is not None and LAUNCHER_TITLE in win.title


def focus(hwnd: int) -> bool:
    """Trae una ventana al frente.

    Windows restringe SetForegroundWindow a procesos que recibieron la última
    entrada; el atajo global cumple esa condición. Si falla, se usa el truco
    de pulsar Alt antes de pedir el foco (validar en la v0.0).
    """
    if not IS_WINDOWS:
        return False
    try:
        if win32gui.IsIconic(hwnd):
            win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
        win32gui.SetForegroundWindow(hwnd)
        return True
    except Exception:  # pywintypes.error
        try:
            import win32api

            win32api.keybd_event(win32con.VK_MENU, 0, 0, 0)
            win32gui.SetForegroundWindow(hwnd)
            win32api.keybd_event(win32con.VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
            return True
        except Exception:
            log.exception("No se pudo dar el foco a la ventana %s", hwnd)
            return False


def minimize(hwnd: int) -> None:
    if IS_WINDOWS:
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)


def focus_launcher() -> bool:
    win = find_window(LAUNCHER_TITLE)
    if win is None:
        log.warning("No se encontró la ventana del launcher (%s)", LAUNCHER_TITLE)
        return False
    return focus(win.hwnd)

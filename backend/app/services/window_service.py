"""Foco y ventanas (Win32). Uno de los módulos que dependen de Windows.

Resultados de la prueba técnica (spikes/05) que se aplican aquí:
- Las apps de Edge comparten el proceso de su perfil: se siguen por ventana
  (hwnd) y se identifican por el perfil (--user-data-dir) de su proceso.
- El foco se pide en cascada: SetForegroundWindow directo, luego con una
  pulsación de Alt inyectada y por último con AttachThreadInput.
- Las ventanas se cierran con WM_CLOSE para que Edge no pida "Restaurar páginas".
"""

from __future__ import annotations

import ctypes
import logging
import sys
import time
from dataclasses import dataclass

log = logging.getLogger(__name__)

IS_WINDOWS = sys.platform == "win32"
if IS_WINDOWS:
    from ctypes import wintypes

    import psutil
    import win32api
    import win32con
    import win32gui
    import win32process

    user32 = ctypes.windll.user32
    user32.GetAncestor.restype = wintypes.HWND

LAUNCHER_TITLE = "NEXUS TV"  # en desarrollo el launcher corre en un navegador normal (Vite)
EDGE_WINDOW_CLASS = "Chrome_WidgetWin_1"
GA_ROOT = 2
VK_MENU = 0x12


@dataclass(frozen=True)
class WindowInfo:
    hwnd: int
    title: str
    pid: int


def profile_pids(user_data_dir: str) -> set[int]:
    """PIDs de msedge.exe que usan un perfil concreto."""
    if not IS_WINDOWS:
        return set()
    needle = f"--user-data-dir={user_data_dir}".lower()
    pids: set[int] = set()
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            if (p.info["name"] or "").lower() == "msedge.exe" and needle in " ".join(p.info["cmdline"] or []).lower():
                pids.add(p.pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            continue
    return pids


def profile_windows(user_data_dir: str) -> list[WindowInfo]:
    """Ventanas principales visibles de Edge que pertenecen a un perfil."""
    if not IS_WINDOWS:
        return []
    pids = profile_pids(user_data_dir)
    if not pids:
        return []
    found: list[WindowInfo] = []

    def cb(hwnd: int, _: object) -> bool:
        if (
            win32gui.IsWindowVisible(hwnd)
            and win32gui.GetClassName(hwnd) == EDGE_WINDOW_CLASS
            and win32gui.GetWindow(hwnd, win32con.GW_OWNER) == 0
        ):
            pid = win32process.GetWindowThreadProcessId(hwnd)[1]
            title = win32gui.GetWindowText(hwnd)
            if pid in pids and title:
                found.append(WindowInfo(hwnd, title, pid))
        return True

    win32gui.EnumWindows(cb, None)
    return found


def find_by_title(fragment: str) -> WindowInfo | None:
    if not IS_WINDOWS:
        return None
    found: list[WindowInfo] = []

    def cb(hwnd: int, _: object) -> bool:
        if win32gui.IsWindowVisible(hwnd) and fragment in win32gui.GetWindowText(hwnd):
            found.append(WindowInfo(hwnd, win32gui.GetWindowText(hwnd), win32process.GetWindowThreadProcessId(hwnd)[1]))
        return True

    win32gui.EnumWindows(cb, None)
    return found[0] if found else None


def foreground_root() -> int:
    if not IS_WINDOWS:
        return 0
    return user32.GetAncestor(user32.GetForegroundWindow(), GA_ROOT) or 0


def is_window(hwnd: int) -> bool:
    return IS_WINDOWS and bool(hwnd) and bool(user32.IsWindow(hwnd))


def _wait_foreground(hwnd: int, timeout: float) -> bool:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        if foreground_root() == hwnd:
            return True
        time.sleep(0.05)
    return False


def focus(hwnd: int) -> str | None:
    """Trae la ventana al frente. Devuelve el método que funcionó o None."""
    if not is_window(hwnd):
        return None
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    if foreground_root() == hwnd:
        return "ya"

    def plain() -> None:
        user32.SetForegroundWindow(hwnd)

    def alt() -> None:
        win32api.keybd_event(VK_MENU, 0, 0, 0)
        win32api.keybd_event(VK_MENU, 0, win32con.KEYEVENTF_KEYUP, 0)
        user32.SetForegroundWindow(hwnd)

    def attach() -> None:
        cur = win32api.GetCurrentThreadId()
        fg_thread = win32process.GetWindowThreadProcessId(user32.GetForegroundWindow())[0]
        user32.AttachThreadInput(cur, fg_thread, True)
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            user32.AttachThreadInput(cur, fg_thread, False)

    for name, method in (("plain", plain), ("alt", alt), ("attach", attach)):
        method()
        if _wait_foreground(hwnd, 0.6):
            return name
    fg = foreground_root()
    blocker = win32gui.GetWindowText(fg) if fg else None
    log.warning("No se pudo dar el foco a la ventana %s; en primer plano: %r", hwnd, blocker)
    return None


def window_rect(hwnd: int) -> tuple[int, int, int, int] | None:
    """(izquierda, arriba, derecha, abajo) de la ventana en coordenadas de pantalla."""
    if not is_window(hwnd):
        return None
    return win32gui.GetWindowRect(hwnd)


def minimize(hwnd: int) -> None:
    if is_window(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_MINIMIZE)


def close_window(hwnd: int) -> None:
    if is_window(hwnd):
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)


class LauncherWindow:
    """Localiza la ventana del launcher por su perfil de Edge (o por título en desarrollo)."""

    def __init__(self, user_data_dir: str | None) -> None:
        self._profile = user_data_dir
        self._hwnd = 0

    def hwnd(self) -> int:
        if is_window(self._hwnd):
            return self._hwnd
        win = None
        if self._profile:
            wins = profile_windows(self._profile)
            win = wins[0] if wins else None
        win = win or find_by_title(LAUNCHER_TITLE)
        self._hwnd = win.hwnd if win else 0
        return self._hwnd

    def is_focused(self) -> bool:
        fg = foreground_root()
        if fg and fg == self._hwnd and is_window(fg):
            return True
        return bool(fg) and fg == self.hwnd()

    def focus(self) -> bool:
        hwnd = self.hwnd()
        if not hwnd:
            log.warning("No se encontró la ventana del launcher")
            return False
        return focus(hwnd) is not None

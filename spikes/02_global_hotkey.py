"""Prueba 2 (v0.0): registrar un atajo global y devolver el foco a otra ventana.

Uso:  python spikes/02_global_hotkey.py "Bloc de notas"
1. Abre la ventana destino (p. ej. el Bloc de notas).
2. Ejecuta el script y abre Edge en kiosco con 01_edge_kiosk.py.
3. Pulsa Ctrl + Alt + Inicio: la ventana destino debe volver al frente.
Ctrl + C para salir.
"""

import ctypes
import sys
from ctypes import wintypes

import win32con
import win32gui

MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
VK_HOME = 0x24
WM_HOTKEY = 0x0312
HOTKEY_ID = 1

target = sys.argv[1] if len(sys.argv) > 1 else "Bloc de notas"
user32 = ctypes.windll.user32


def find_window(fragment: str) -> int | None:
    found: list[int] = []

    def cb(hwnd: int, _: object) -> bool:
        if win32gui.IsWindowVisible(hwnd) and fragment.lower() in win32gui.GetWindowText(hwnd).lower():
            found.append(hwnd)
        return True

    win32gui.EnumWindows(cb, None)
    return found[0] if found else None


def bring_to_front() -> None:
    fg = win32gui.GetForegroundWindow()
    print(f"En primer plano: {win32gui.GetWindowText(fg)!r}")
    hwnd = find_window(target)
    if hwnd is None:
        print(f"No encontré una ventana con {target!r}")
        return
    win32gui.ShowWindow(fg, win32con.SW_MINIMIZE)
    win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)
    try:
        win32gui.SetForegroundWindow(hwnd)
        print(f"Foco devuelto a {win32gui.GetWindowText(hwnd)!r}")
    except Exception as e:  # noqa: BLE001
        print(f"SetForegroundWindow falló: {e}")


if not user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_HOME):
    sys.exit("No se pudo registrar Ctrl + Alt + Inicio (¿lo usa otra aplicación?)")

print(f"Atajo registrado. Pulsa Ctrl + Alt + Inicio para volver a {target!r}.")
msg = wintypes.MSG()
try:
    while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
        if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
            bring_to_front()
finally:
    user32.UnregisterHotKey(None, HOTKEY_ID)

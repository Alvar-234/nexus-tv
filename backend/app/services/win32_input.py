"""Inyección de teclas con SendInput de Win32 (vía ctypes).

Windows no permite inyectar teclas en ventanas que se ejecutan como
administrador (UIPI); por eso ninguna aplicación se lanza elevada.
"""

import ctypes
import sys
from ctypes import wintypes

IS_WINDOWS = sys.platform == "win32"

INPUT_MOUSE = 0
INPUT_KEYBOARD = 1
KEYEVENTF_EXTENDEDKEY = 0x0001
KEYEVENTF_KEYUP = 0x0002
KEYEVENTF_UNICODE = 0x0004
MOUSEEVENTF_LEFTDOWN = 0x0002
MOUSEEVENTF_LEFTUP = 0x0004
MOUSEEVENTF_WHEEL = 0x0800
WHEEL_DELTA = 120

# Códigos de tecla virtual usados por el Input Manager.
VK = {
    "left": 0x25,
    "up": 0x26,
    "right": 0x27,
    "down": 0x28,
    "enter": 0x0D,
    "escape": 0x1B,
    "space": 0x20,
    "home": 0x24,
    "volume_up": 0xAF,
    "volume_down": 0xAE,
    "media_play_pause": 0xB3,
    "browser_back": 0xA6,
    "backspace": 0x08,
}

EXTENDED_KEYS = {0x25, 0x26, 0x27, 0x28, 0x24}

ULONG_PTR = ctypes.c_size_t


class KEYBDINPUT(ctypes.Structure):
    _fields_ = [
        ("wVk", wintypes.WORD),
        ("wScan", wintypes.WORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class MOUSEINPUT(ctypes.Structure):
    _fields_ = [
        ("dx", wintypes.LONG),
        ("dy", wintypes.LONG),
        ("mouseData", wintypes.DWORD),
        ("dwFlags", wintypes.DWORD),
        ("time", wintypes.DWORD),
        ("dwExtraInfo", ULONG_PTR),
    ]


class _INPUTUNION(ctypes.Union):
    _fields_ = [("ki", KEYBDINPUT), ("mi", MOUSEINPUT)]


class INPUT(ctypes.Structure):
    _anonymous_ = ("u",)
    _fields_ = [("type", wintypes.DWORD), ("u", _INPUTUNION)]


def _key_event(vk: int, up: bool) -> INPUT:
    flags = KEYEVENTF_KEYUP if up else 0
    if vk in EXTENDED_KEYS:
        flags |= KEYEVENTF_EXTENDEDKEY
    return INPUT(type=INPUT_KEYBOARD, ki=KEYBDINPUT(wVk=vk, wScan=0, dwFlags=flags, time=0, dwExtraInfo=0))


def _send(events: list[INPUT]) -> bool:
    if not IS_WINDOWS or not events:
        return False
    arr = (INPUT * len(events))(*events)
    return ctypes.windll.user32.SendInput(len(events), arr, ctypes.sizeof(INPUT)) == len(events)


def _mouse_event(flags: int, data: int = 0) -> INPUT:
    mi = MOUSEINPUT(dx=0, dy=0, mouseData=data & 0xFFFFFFFF, dwFlags=flags, time=0, dwExtraInfo=0)
    return INPUT(type=INPUT_MOUSE, mi=mi)


def click() -> bool:
    """Clic izquierdo donde esté el puntero."""
    return _send([_mouse_event(MOUSEEVENTF_LEFTDOWN), _mouse_event(MOUSEEVENTF_LEFTUP)])


def scroll(notches: int) -> bool:
    """Rueda del ratón: positivo sube, negativo baja."""
    return _send([_mouse_event(MOUSEEVENTF_WHEEL, notches * WHEEL_DELTA)])


def type_text(text: str) -> bool:
    """Escribe texto como caracteres Unicode: sin modificadores, no puede disparar atajos."""
    events: list[INPUT] = []
    for unit in _utf16_units(text):
        for up in (False, True):
            flags = KEYEVENTF_UNICODE | (KEYEVENTF_KEYUP if up else 0)
            ki = KEYBDINPUT(wVk=0, wScan=unit, dwFlags=flags, time=0, dwExtraInfo=0)
            events.append(INPUT(type=INPUT_KEYBOARD, ki=ki))
    return _send(events)


def _utf16_units(text: str) -> list[int]:
    data = text.encode("utf-16-le")
    return [int.from_bytes(data[i : i + 2], "little") for i in range(0, len(data), 2)]


def cursor_pos() -> tuple[int, int]:
    pt = wintypes.POINT()
    ctypes.windll.user32.GetCursorPos(ctypes.byref(pt))
    return pt.x, pt.y


def set_cursor(x: int, y: int) -> bool:
    return IS_WINDOWS and bool(ctypes.windll.user32.SetCursorPos(x, y))


def press_key(name: str) -> bool:
    """Pulsa y suelta una tecla en la ventana que tenga el foco."""
    if not IS_WINDOWS:
        return False
    vk = VK[name]
    events = (INPUT * 2)(_key_event(vk, up=False), _key_event(vk, up=True))
    sent = ctypes.windll.user32.SendInput(2, events, ctypes.sizeof(INPUT))
    return sent == 2

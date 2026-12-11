"""Dobles de prueba para los servicios que dependen de Windows."""

from __future__ import annotations

import itertools
from dataclasses import dataclass


@dataclass(frozen=True)
class FakeWin:
    hwnd: int
    title: str = "app"
    pid: int = 1


class FakeWindows:
    """Imita la interfaz de window_service sin tocar el escritorio."""

    def __init__(self) -> None:
        self.windows: set[int] = set()
        self.foreground = 0
        self.closed: list[int] = []
        self.minimized: list[int] = []
        self.focused: list[int] = []
        self._ids = itertools.count(100)
        self.launcher_focus_calls = 0
        fake = self

        class LauncherWindow:
            def __init__(self, _profile: str | None) -> None:
                self.hwnd_value = 1
                fake.windows.add(1)

            def hwnd(self) -> int:
                return 1

            def is_focused(self) -> bool:
                return fake.foreground == 1

            def focus(self) -> bool:
                fake.launcher_focus_calls += 1
                fake.foreground = 1
                return True

        self.LauncherWindow = LauncherWindow

    def spawn(self) -> int:
        """Simula que Edge abre una ventana nueva y la pone al frente."""
        hwnd = next(self._ids)
        self.windows.add(hwnd)
        self.foreground = hwnd
        return hwnd

    def profile_windows(self, _profile: str) -> list[FakeWin]:
        return [FakeWin(h) for h in sorted(self.windows) if h != 1]

    def is_window(self, hwnd: int) -> bool:
        return hwnd in self.windows

    def foreground_root(self) -> int:
        return self.foreground

    def focus(self, hwnd: int) -> str | None:
        self.focused.append(hwnd)
        self.foreground = hwnd
        return "plain"

    def minimize(self, hwnd: int) -> None:
        self.minimized.append(hwnd)

    def close_window(self, hwnd: int) -> None:
        self.closed.append(hwnd)
        self.windows.discard(hwnd)


class FakeEndpoint:
    """IAudioEndpointVolume falso: nivel escalar 0–1 y silencio."""

    def __init__(self, level: float = 0.3, muted: bool = False) -> None:
        self.level = level
        self.muted = muted

    def GetMasterVolumeLevelScalar(self) -> float:  # noqa: N802
        return self.level

    def SetMasterVolumeLevelScalar(self, value: float, _ctx: object) -> None:  # noqa: N802
        self.level = value

    def GetMute(self) -> int:  # noqa: N802
        return int(self.muted)

    def SetMute(self, value: int, _ctx: object) -> None:  # noqa: N802
        self.muted = bool(value)

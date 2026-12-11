"""Application Manager (sección 6).

Solo lanza aplicaciones del registro de config.json: el cliente envía un
identificador, nunca una URL ni un comando. Los procesos se inician con una
lista de argumentos y sin shell=True.

Cada app se sigue por su ventana (hwnd), no por su proceso: todas comparten el
proceso del perfil de streaming de Edge (resultado de spikes/05).
"""

from __future__ import annotations

import logging
import subprocess
import threading
import time
from types import ModuleType

from ..models import AppConfig, Application
from . import window_service

log = logging.getLogger(__name__)

LAUNCH_TIMEOUT = 15.0


class UnknownApplication(Exception):
    pass


class AppManager:
    def __init__(self, config: AppConfig, windows: ModuleType = window_service) -> None:
        self._config = config
        self._win = windows
        edge = config.settings.edge
        self._edge_path = edge.get("path", "msedge")
        self._profile = edge.get("user_data_dir", "")
        self.launcher = windows.LauncherWindow(edge.get("launcher_user_data_dir"))
        self._hwnds: dict[str, int] = {}
        self._lock = threading.Lock()

    @property
    def applications(self) -> list[Application]:
        return [a for a in self._config.applications if a.enabled]

    def get(self, app_id: str) -> Application:
        for app in self.applications:
            if app.id == app_id:
                return app
        raise UnknownApplication(app_id)

    def build_command(self, app: Application) -> list[str]:
        cmd = [self._edge_path]
        if self._profile:
            cmd.append(f"--user-data-dir={self._profile}")
        cmd += ["--no-first-run", "--no-default-browser-check"]
        # Navegación espacial de Chromium: las flechas saltan entre enlaces y botones,
        # como en un televisor (decisión D13). Vale para todo el perfil de streaming.
        cmd.append("--enable-spatial-navigation")
        if app.mode == "app":
            cmd += [f"--app={app.url}", "--start-maximized"]
        else:  # external: ventana normal, para depuración
            cmd.append(app.url)
        return cmd

    # ------------------------------------------------------------- estado
    @property
    def open_apps(self) -> list[str]:
        """Apps con ventana abierta, en el orden del registro."""
        alive = {i for i, h in list(self._hwnds.items()) if self._win.is_window(h)}
        for dead in set(self._hwnds) - alive:
            self._hwnds.pop(dead, None)
        return [a.id for a in self.applications if a.id in alive]

    @property
    def active_hwnd(self) -> int:
        """Ventana de la app de NEXUS TV que está en primer plano, o 0."""
        fg = self._win.foreground_root()
        return fg if fg and fg in self._hwnds.values() else 0

    @property
    def active_app_id(self) -> str | None:
        fg = self._win.foreground_root()
        for app_id, hwnd in self._hwnds.items():
            if hwnd == fg:
                return app_id
        return None

    # ------------------------------------------------------------- acciones
    def launch(self, app_id: str) -> Application:
        """Abre la app o, si ya tiene ventana, la trae al frente."""
        app = self.get(app_id)
        with self._lock:
            hwnd = self._hwnds.get(app.id, 0)
            if self._win.is_window(hwnd):
                log.info("Enfocando %s (ya abierta)", app.id)
                self._win.focus(hwnd)
                return app

            before = {w.hwnd for w in self._win.profile_windows(self._profile)}
            log.info("Lanzando %s", app.id)
            subprocess.Popen(self.build_command(app), shell=False)  # noqa: S603 - comando del registro
            hwnd = self._wait_new_window(before)
            if not hwnd:
                log.warning("%s no abrió ventana en %.0f s", app.id, LAUNCH_TIMEOUT)
                return app
            self._hwnds[app.id] = hwnd
            if self._win.foreground_root() != hwnd:
                self._win.focus(hwnd)
            return app

    def close(self, app_id: str) -> None:
        app = self.get(app_id)
        with self._lock:
            hwnd = self._hwnds.pop(app.id, 0)
            was_active = hwnd and self._win.foreground_root() == hwnd
            if self._win.is_window(hwnd):
                log.info("Cerrando %s", app.id)
                self._win.close_window(hwnd)
            if was_active:
                self.launcher.focus()

    def go_home(self) -> None:
        """Devuelve el foco al launcher (atajo global, botón Inicio o API)."""
        fg = self._win.foreground_root()
        if fg in self._hwnds.values():
            self._win.minimize(fg)
        self.launcher.focus()

    def _wait_new_window(self, before: set[int]) -> int:
        end = time.monotonic() + LAUNCH_TIMEOUT
        while time.monotonic() < end:
            for w in self._win.profile_windows(self._profile):
                if w.hwnd not in before and w.hwnd not in self._hwnds.values():
                    return w.hwnd
            time.sleep(0.2)
        return 0

"""Application Manager (sección 6).

Solo lanza aplicaciones del registro de config.json: el cliente envía un
identificador, nunca una URL ni un comando. Los procesos se inician con una
lista de argumentos y sin shell=True.
"""

from __future__ import annotations

import logging
import subprocess
from dataclasses import dataclass

from ..models import AppConfig, Application
from . import window_service

log = logging.getLogger(__name__)


class UnknownApplication(Exception):
    pass


@dataclass
class RunningApp:
    app_id: str
    process: subprocess.Popen


class AppManager:
    def __init__(self, config: AppConfig) -> None:
        self._config = config
        self._running: dict[str, RunningApp] = {}
        self.active_app_id: str | None = None

    @property
    def applications(self) -> list[Application]:
        return [a for a in self._config.applications if a.enabled]

    def get(self, app_id: str) -> Application:
        for app in self.applications:
            if app.id == app_id:
                return app
        raise UnknownApplication(app_id)

    def build_command(self, app: Application) -> list[str]:
        edge = self._config.settings.edge
        cmd = [edge.get("path", "msedge")]
        if profile := edge.get("user_data_dir"):
            cmd.append(f"--user-data-dir={profile}")
        if app.mode == "app":
            cmd.append(f"--app={app.url}")
        elif app.mode == "kiosk":
            cmd += ["--kiosk", app.url, "--edge-kiosk-type=fullscreen"]
        else:  # external
            cmd.append(app.url)
        return cmd

    def launch(self, app_id: str) -> Application:
        app = self.get(app_id)
        cmd = self.build_command(app)
        log.info("Lanzando %s", app.id)
        process = subprocess.Popen(cmd, shell=False)  # noqa: S603 - comando del registro
        self._running[app.id] = RunningApp(app.id, process)
        self.active_app_id = app.id
        return app

    def close(self, app_id: str) -> None:
        running = self._running.pop(app_id, None)
        if running and running.process.poll() is None:
            running.process.terminate()
        if self.active_app_id == app_id:
            self.active_app_id = None

    def go_home(self) -> None:
        """Devuelve el foco al launcher (atajo global o botón Inicio)."""
        fg = window_service.foreground_window()
        if fg and window_service.LAUNCHER_TITLE not in fg.title:
            window_service.minimize(fg.hwnd)
        window_service.focus_launcher()
        self.active_app_id = None

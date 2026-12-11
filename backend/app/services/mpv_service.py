"""Control de MPV por IPC (named pipe en Windows). Se completa en la v0.3."""

from __future__ import annotations

import asyncio
import json
import logging
import subprocess

from ..models import Action

log = logging.getLogger(__name__)

DEFAULT_PIPE = r"\\.\pipe\nexus-mpv"


class MpvService:
    def __init__(self, path: str = "mpv", ipc_pipe: str = DEFAULT_PIPE, hwdec: str = "auto-safe") -> None:
        self._path = path
        self._pipe = ipc_pipe
        self._hwdec = hwdec
        self._process: subprocess.Popen | None = None
        self.current_media_id: str | None = None

    @property
    def is_active(self) -> bool:
        return self._process is not None and self._process.poll() is None

    def play(self, url: str, media_id: str) -> None:
        self.stop()
        cmd = [
            self._path,
            f"--input-ipc-server={self._pipe}",
            f"--hwdec={self._hwdec}",
            "--fullscreen",
            "--force-window=yes",
            "--volume=100",  # el volumen es el del sistema (decisión D5)
            url,
        ]
        self._process = subprocess.Popen(cmd, shell=False)  # noqa: S603
        self.current_media_id = media_id

    def stop(self) -> None:
        if self._process is not None and self.is_active:
            self._command("quit")
            try:
                self._process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                self._process.kill()
        self._process = None
        self.current_media_id = None

    def toggle_pause(self) -> None:
        self._command("cycle", "pause")

    def seek(self, seconds: float, relative: bool = True) -> None:
        self._command("seek", seconds, "relative" if relative else "absolute")

    async def handle_action(self, action: Action) -> None:
        mapping = {
            Action.PLAY_PAUSE: self.toggle_pause,
            Action.SELECT: self.toggle_pause,
            Action.LEFT: lambda: self.seek(-10),
            Action.RIGHT: lambda: self.seek(10),
            Action.BACK: self.stop,
        }
        if fn := mapping.get(action):
            await asyncio.to_thread(fn)

    def _command(self, *args: object) -> None:
        payload = json.dumps({"command": list(args)}).encode() + b"\n"
        try:
            with open(self._pipe, "r+b", buffering=0) as pipe:
                pipe.write(payload)
        except OSError:
            log.warning("MPV no responde en %s", self._pipe)

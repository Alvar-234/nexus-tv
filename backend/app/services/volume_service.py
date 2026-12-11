"""Volumen del sistema con pycaw (sección 7.3, decisión D5).

Un solo volumen para todo: el del dispositivo de salida predeterminado
(el televisor por HDMI). Las llamadas COM se hacen siempre en un hilo propio
con COM inicializado; el dispositivo se vuelve a pedir en cada operación para
seguir los cambios de salida (p. ej., al conectar el HDMI).
"""

from __future__ import annotations

import logging
import sys
from concurrent.futures import ThreadPoolExecutor
from dataclasses import asdict, dataclass

log = logging.getLogger(__name__)

STEP = 2  # puntos por pulsación de vol_up / vol_down


@dataclass
class VolumeState:
    level: int
    muted: bool
    device: str

    def as_dict(self) -> dict:
        return asdict(self)


class VolumeUnavailable(Exception):
    pass


def _com_init() -> None:
    import comtypes

    comtypes.CoInitialize()


def _pycaw_endpoint():
    from pycaw.pycaw import AudioUtilities

    dev = AudioUtilities.GetSpeakers()
    return dev.FriendlyName or "Salida de audio", dev.EndpointVolume


class VolumeService:
    """`endpoint` permite inyectar un dispositivo falso en las pruebas."""

    def __init__(self, endpoint=None) -> None:
        self._endpoint = endpoint
        self._pool = None
        if endpoint is None and sys.platform == "win32":
            self._pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="volume", initializer=_com_init)

    def _run(self, fn):
        if self._endpoint is not None:
            return fn(*self._endpoint())
        if self._pool is None:
            raise VolumeUnavailable("Volumen del sistema no disponible en este sistema")

        def task():
            return fn(*_pycaw_endpoint())

        try:
            return self._pool.submit(task).result(timeout=3)
        except Exception as e:  # sin dispositivo de salida, COM caído...
            log.warning("Volumen no disponible: %s", e)
            raise VolumeUnavailable("No hay dispositivo de audio disponible") from e

    @staticmethod
    def _state(name, ev) -> VolumeState:
        return VolumeState(round(ev.GetMasterVolumeLevelScalar() * 100), bool(ev.GetMute()), name)

    def get(self) -> VolumeState:
        return self._run(self._state)

    def set_level(self, level: int) -> VolumeState:
        def fn(name, ev):
            ev.SetMasterVolumeLevelScalar(max(0, min(100, level)) / 100, None)
            if ev.GetMute():
                ev.SetMute(0, None)  # como en un televisor: cambiar el volumen quita el silencio
            return self._state(name, ev)

        return self._run(fn)

    def change(self, delta: int) -> VolumeState:
        def fn(name, ev):
            current = round(ev.GetMasterVolumeLevelScalar() * 100)
            ev.SetMasterVolumeLevelScalar(max(0, min(100, current + delta)) / 100, None)
            if ev.GetMute():
                ev.SetMute(0, None)
            return self._state(name, ev)

        return self._run(fn)

    def set_muted(self, muted: bool) -> VolumeState:
        def fn(name, ev):
            ev.SetMute(1 if muted else 0, None)
            return self._state(name, ev)

        return self._run(fn)

    def try_get(self) -> dict | None:
        try:
            return self.get().as_dict()
        except VolumeUnavailable:
            return None

    def close(self) -> None:
        if self._pool:
            self._pool.shutdown(wait=False)

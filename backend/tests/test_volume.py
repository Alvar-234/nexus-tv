import asyncio

import pytest

from backend.app.models import Action
from backend.app.services.input_manager import InputManager
from backend.app.services.volume_service import STEP, VolumeService

from .fakes import FakeEndpoint


def service(level=0.3, muted=False):
    ep = FakeEndpoint(level, muted)
    return VolumeService(endpoint=lambda: ("TV (HDMI)", ep)), ep


def test_lee_nivel_silencio_y_dispositivo():
    vol, _ = service(0.42, True)
    assert vol.get().as_dict() == {"level": 42, "muted": True, "device": "TV (HDMI)"}


def test_nivel_absoluto_se_limita_y_quita_el_silencio():
    vol, ep = service(muted=True)
    assert vol.set_level(150).level == 100
    assert ep.muted is False
    assert vol.set_level(-5).level == 0


def test_pasos_de_vol_up_y_vol_down():
    vol, _ = service(0.5)
    assert vol.change(STEP).level == 52
    assert vol.change(-STEP).level == 50


def test_silenciar_no_cambia_el_nivel():
    vol, _ = service(0.5)
    state = vol.set_muted(True)
    assert (state.level, state.muted) == (50, True)


class _Apps:
    def go_home(self):
        pass


class _Mpv:
    is_active = True  # aunque MPV esté activo, el volumen va al sistema

    async def handle_action(self, action):
        raise AssertionError("el volumen no debe ir a MPV")


@pytest.mark.parametrize(("action", "expected"), [(Action.VOL_UP, 32), (Action.VOL_DOWN, 28)])
def test_el_input_manager_manda_el_volumen_al_sistema(action, expected):
    vol, _ = service(0.3)

    async def sink(_):
        raise AssertionError

    target = asyncio.run(InputManager(_Apps(), _Mpv(), vol, sink).handle(action))
    assert target == "volume"
    assert vol.get().level == expected

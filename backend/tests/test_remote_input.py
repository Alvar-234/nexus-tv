import asyncio

import pytest
from pydantic import ValidationError

from backend.app.models import Action
from backend.app.models.schemas import RemoteMessage
from backend.app.services import input_manager as im
from backend.app.services.input_manager import InputManager


@pytest.mark.parametrize(
    "raw",
    [
        {},  # ningún campo
        {"action": "up", "click": "left"},  # dos campos
        {"pointer": {"dx": 999, "dy": 0}},  # fuera de rango
        {"scroll": 50},
        {"text": ""},
        {"text": "x" * 65},
        {"text": "hola\n"},  # caracteres de control
        {"text": "\x1b[A"},
        {"key": "f4"},  # solo backspace
        {"click": "right"},
        {"command": "calc.exe"},  # campos desconocidos
    ],
)
def test_mensajes_invalidos(raw):
    with pytest.raises(ValidationError):
        RemoteMessage.model_validate(raw)


def test_mensajes_validos():
    assert RemoteMessage.model_validate({"action": "up"}).action is Action.UP
    assert RemoteMessage.model_validate({"text": "lofi música ñ"}).text == "lofi música ñ"
    assert RemoteMessage.model_validate({"pointer": {"dx": -5, "dy": 12}}).pointer.dy == 12


class _Apps:
    def __init__(self, hwnd):
        self.active_hwnd = hwnd


class _Input:
    """Sustituye a win32_input y registra lo que se habría inyectado."""

    def __init__(self, pos=(0, 0)):
        self.pos = pos
        self.calls = []

    def cursor_pos(self):
        return self.pos

    def set_cursor(self, x, y):
        self.pos = (x, y)
        self.calls.append(("move", x, y))

    def click(self):
        self.calls.append(("click",))

    def scroll(self, n):
        self.calls.append(("scroll", n))

    def type_text(self, t):
        self.calls.append(("text", t))

    def press_key(self, k):
        self.calls.append(("key", k))


@pytest.fixture
def setup(monkeypatch):
    fake = _Input()
    monkeypatch.setattr(im, "win32_input", fake)
    monkeypatch.setattr(im.window_service, "window_rect", lambda h: (100, 100, 1100, 700) if h else None)

    def make(hwnd=42):
        return InputManager(_Apps(hwnd), None, None, None), fake

    return make


def run(mgr, raw):
    return asyncio.run(mgr.handle_message(RemoteMessage.model_validate(raw)))


def test_sin_app_en_primer_plano_no_se_inyecta_nada(setup):
    mgr, fake = setup(hwnd=0)
    for raw in ({"pointer": {"dx": 5, "dy": 5}}, {"click": "left"}, {"text": "hola"}, {"key": "backspace"}):
        assert run(mgr, raw) == "ignored"
    assert fake.calls == []


def test_el_puntero_entra_por_el_centro_y_no_sale_de_la_ventana(setup):
    mgr, fake = setup()
    run(mgr, {"pointer": {"dx": 0, "dy": 0}})
    assert fake.pos == (600, 400)
    run(mgr, {"pointer": {"dx": 400, "dy": 400}})
    run(mgr, {"pointer": {"dx": 400, "dy": 400}})
    assert fake.pos == (1099, 699)


def test_clic_fuera_de_la_app_se_ignora(setup):
    mgr, fake = setup()
    fake.pos = (5, 5)
    assert run(mgr, {"click": "left"}) == "ignored"
    fake.pos = (300, 300)
    assert run(mgr, {"click": "left"}) == "external"
    assert fake.calls == [("click",)]


def test_texto_y_borrar_van_a_la_app(setup):
    mgr, fake = setup()
    run(mgr, {"text": "lofi"})
    run(mgr, {"key": "backspace"})
    run(mgr, {"scroll": -3})
    assert fake.calls == [("text", "lofi"), ("key", "backspace"), ("scroll", -3)]

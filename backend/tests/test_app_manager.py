import subprocess

import pytest
from pydantic import ValidationError

from backend.app.models import AppConfig
from backend.app.services import app_manager as am
from backend.app.services.app_manager import AppManager, UnknownApplication

from .fakes import FakeWindows

RAW = {
    "applications": [
        {"id": "yt", "name": "YouTube", "type": "web", "url": "https://www.youtube.com"},
        {"id": "nf", "name": "Netflix", "type": "streaming", "url": "https://www.netflix.com"},
        {"id": "off", "name": "Off", "type": "web", "url": "https://example.com", "enabled": False},
    ],
    "settings": {"edge": {"path": "msedge.exe", "user_data_dir": "C:\\perfil", "launcher_user_data_dir": "C:\\l"}},
}
CONFIG = AppConfig.model_validate(RAW)


@pytest.fixture
def env(monkeypatch):
    win = FakeWindows()
    launched: list[list[str]] = []

    def fake_popen(cmd, shell=False):
        assert shell is False
        launched.append(cmd)
        win.spawn()

    monkeypatch.setattr(subprocess, "Popen", fake_popen)
    monkeypatch.setattr(am, "LAUNCH_TIMEOUT", 0.5)
    return AppManager(CONFIG, windows=win), win, launched


def test_solo_lista_aplicaciones_habilitadas():
    assert [a.id for a in AppManager(CONFIG, windows=FakeWindows()).applications] == ["yt", "nf"]


def test_comando_modo_app_con_perfil_de_streaming():
    mgr = AppManager(CONFIG, windows=FakeWindows())
    assert mgr.build_command(mgr.get("yt")) == [
        "msedge.exe",
        "--user-data-dir=C:\\perfil",
        "--no-first-run",
        "--no-default-browser-check",
        "--enable-spatial-navigation",
        "--app=https://www.youtube.com",
        "--start-maximized",
    ]


def test_el_registro_no_admite_kiosco_ni_urls_sin_https():
    bad_mode = {**RAW["applications"][0], "mode": "kiosk"}
    bad_url = {**RAW["applications"][0], "url": "file:///C:/Windows"}
    for app in (bad_mode, bad_url):
        with pytest.raises(ValidationError):
            AppConfig.model_validate({"applications": [app]})


def test_rechaza_ids_no_registrados_o_deshabilitados():
    mgr = AppManager(CONFIG, windows=FakeWindows())
    with pytest.raises(UnknownApplication):
        mgr.get("off")
    with pytest.raises(UnknownApplication):
        mgr.get("https://evil.example")


def test_lanzar_sigue_la_ventana_y_la_marca_activa(env):
    mgr, win, launched = env
    mgr.launch("nf")
    assert len(launched) == 1
    assert mgr.active_app_id == "nf"
    assert mgr.open_apps == ["nf"]


def test_relanzar_enfoca_la_ventana_existente_sin_abrir_otra(env):
    mgr, win, launched = env
    mgr.launch("nf")
    hwnd = win.foreground
    mgr.go_home()
    assert mgr.active_app_id is None
    mgr.launch("nf")
    assert len(launched) == 1
    assert win.foreground == hwnd


def test_inicio_minimiza_la_app_y_enfoca_el_launcher(env):
    mgr, win, _ = env
    mgr.launch("yt")
    hwnd = win.foreground
    mgr.go_home()
    assert win.minimized == [hwnd]
    assert win.foreground == 1
    assert mgr.open_apps == ["yt"]


def test_cerrar_usa_wm_close_y_vuelve_al_launcher(env):
    mgr, win, _ = env
    mgr.launch("yt")
    hwnd = win.foreground
    mgr.close("yt")
    assert win.closed == [hwnd]
    assert mgr.open_apps == []
    assert win.foreground == 1


def test_una_ventana_cerrada_por_fuera_deja_de_contar(env):
    mgr, win, _ = env
    mgr.launch("yt")
    win.windows.discard(win.foreground)  # el usuario la cerró con Alt+F4
    assert mgr.open_apps == []

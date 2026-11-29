import pytest

from backend.app.models import AppConfig
from backend.app.services.app_manager import AppManager, UnknownApplication

CONFIG = AppConfig.model_validate(
    {
        "applications": [
            {"id": "yt", "name": "YouTube", "type": "web", "url": "https://www.youtube.com", "mode": "app"},
            {"id": "nf", "name": "Netflix", "type": "streaming", "url": "https://www.netflix.com", "mode": "kiosk"},
            {"id": "off", "name": "Off", "type": "web", "url": "https://example.com", "enabled": False},
        ],
        "settings": {"edge": {"path": "msedge.exe", "user_data_dir": "C:\\perfil"}},
    }
)


def test_solo_lista_aplicaciones_habilitadas():
    assert [a.id for a in AppManager(CONFIG).applications] == ["yt", "nf"]


def test_comando_modo_app():
    mgr = AppManager(CONFIG)
    assert mgr.build_command(mgr.get("yt")) == [
        "msedge.exe",
        "--user-data-dir=C:\\perfil",
        "--app=https://www.youtube.com",
    ]


def test_comando_modo_kiosco():
    mgr = AppManager(CONFIG)
    assert mgr.build_command(mgr.get("nf"))[-3:] == [
        "--kiosk",
        "https://www.netflix.com",
        "--edge-kiosk-type=fullscreen",
    ]


def test_rechaza_ids_no_registrados_o_deshabilitados():
    mgr = AppManager(CONFIG)
    with pytest.raises(UnknownApplication):
        mgr.get("off")
    with pytest.raises(UnknownApplication):
        mgr.get("https://evil.example")

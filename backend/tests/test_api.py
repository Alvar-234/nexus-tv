import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from backend.app.main import app
from backend.app.services.volume_service import VolumeService

from .fakes import FakeEndpoint

LAUNCHER = "http://localhost:8000"


def client(host: str = "127.0.0.1") -> TestClient:
    return TestClient(app, client=(host, 50000))


@pytest.fixture
def local():
    with client() as c:
        # Nunca se toca el volumen real del equipo en las pruebas.
        endpoint = FakeEndpoint(0.3)
        c.app.state.services.volume = VolumeService(endpoint=lambda: ("TV (HDMI)", endpoint))
        yield c


def pair_phone(local: TestClient) -> tuple[TestClient, dict]:
    pin = local.post("/api/pairing/start").json()["pin"]
    phone = client("192.168.1.50")  # sin "with": comparte los servicios del cliente local
    token = phone.post("/api/pairing", json={"pin": pin, "device_name": "test"}).json()["token"]
    return phone, {"Authorization": f"Bearer {token}"}


def test_launcher_local_no_necesita_token(local):
    r = local.get("/api/applications", headers={"Origin": LAUNCHER})
    assert r.status_code == 200
    apps = r.json()
    assert any(a["id"] == "youtube" for a in apps)
    assert all("url" not in a for a in apps)  # los clientes no reciben URLs


def test_pagina_web_local_con_otro_origin_es_rechazada(local):
    evil = {"Origin": "https://evil.example"}
    assert local.post("/api/input", json={"action": "up"}, headers=evil).status_code == 403
    assert local.post("/api/pairing/start", headers=evil).status_code == 403


def test_celular_sin_token_es_rechazado():
    with client("192.168.1.50") as c:
        assert c.get("/api/applications").status_code == 401
        assert c.post("/api/input", json={"action": "up"}).status_code == 401


def test_flujo_de_vinculacion(local):
    phone, auth = pair_phone(local)
    assert phone.post("/api/pairing/start").status_code == 403  # solo el TV genera PIN
    r = phone.get("/api/status", headers=auth)
    assert r.status_code == 200
    assert r.json()["volume"]["level"] == 30
    assert "open_apps" in r.json()


def test_accion_no_normalizada_es_rechazada(local):
    assert local.post("/api/input", json={"action": "rm -rf"}).status_code == 422


@pytest.mark.parametrize("app_id", ["desconocida", "..config", "NETFLIX", "a" * 40, "net flix"])
def test_aplicacion_no_registrada_o_mal_formada(local, app_id):
    assert local.post(f"/api/applications/{app_id}/launch").status_code == 404
    assert local.post(f"/api/applications/{app_id}/close").status_code == 404


def test_una_ruta_no_llega_al_lanzador(local):
    # Con %2F la ruta ni siquiera coincide: nunca llega a AppManager.
    assert local.post("/api/applications/..%2F..%2Fconfig/launch").status_code in (404, 405)


def test_volumen_del_sistema_desde_el_celular(local):
    phone, auth = pair_phone(local)
    assert phone.post("/api/system/volume", json={"level": 55}, headers=auth).json()["level"] == 55
    assert phone.post("/api/system/volume", json={"delta": -5}, headers=auth).json()["level"] == 50
    assert phone.post("/api/system/volume", json={"muted": True}, headers=auth).json()["muted"] is True
    assert phone.post("/api/system/volume", json={}, headers=auth).status_code == 422
    assert phone.post("/api/system/volume", json={"level": 101}, headers=auth).status_code == 422


def test_ws_launcher_exige_el_origin_del_launcher(local):
    with local.websocket_connect("/ws/launcher", headers={"Origin": LAUNCHER}) as ws:
        assert ws.receive_json()["type"] == "status"
    with pytest.raises(WebSocketDisconnect), local.websocket_connect(
        "/ws/launcher", headers={"Origin": "https://evil.example"}
    ) as ws:
        ws.receive_json()


def test_ws_remote_valida_origin_y_token(local):
    phone, auth = pair_phone(local)
    token = auth["Authorization"].split()[1]
    with pytest.raises(WebSocketDisconnect), phone.websocket_connect(
        f"/ws/remote?token={token}", headers={"Origin": "https://evil.example"}
    ) as ws:
        ws.receive_json()
    with phone.websocket_connect(f"/ws/remote?token={token}", headers={"Origin": "http://testserver"}) as ws:
        assert ws.receive_json()["type"] == "status"

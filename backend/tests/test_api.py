from fastapi.testclient import TestClient

from backend.app.main import app


def client(host: str = "127.0.0.1") -> TestClient:
    return TestClient(app, client=(host, 50000))


def test_launcher_local_no_necesita_token():
    with client() as c:
        r = c.get("/api/applications")
        assert r.status_code == 200
        assert any(a["id"] == "youtube" for a in r.json())


def test_celular_sin_token_es_rechazado():
    with client("192.168.1.50") as c:
        assert c.get("/api/applications").status_code == 401
        assert c.post("/api/input", json={"action": "up"}).status_code == 401


def test_flujo_de_vinculacion():
    with client() as local:
        pin = local.post("/api/pairing/start").json()["pin"]
        # Sin "with": comparte los servicios creados por el lifespan del cliente local.
        phone = client("192.168.1.50")
        assert phone.post("/api/pairing/start").status_code == 403  # solo el TV genera PIN
        token = phone.post("/api/pairing", json={"pin": pin, "device_name": "test"}).json()["token"]
        r = phone.get("/api/status", headers={"Authorization": f"Bearer {token}"})
        assert r.status_code == 200


def test_accion_no_normalizada_es_rechazada():
    with client() as c:
        assert c.post("/api/input", json={"action": "rm -rf"}).status_code == 422


def test_aplicacion_no_registrada():
    with client() as c:
        assert c.post("/api/applications/desconocida/launch").status_code == 404

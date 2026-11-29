import pytest

from backend.app.services.pairing_service import (
    InvalidPin,
    PairingLocked,
    PairingService,
)


def test_pin_valido_emite_token_y_solo_sirve_una_vez():
    svc = PairingService()
    pin, _ = svc.new_pin()
    token = svc.pair(pin, "test")
    assert svc.validate(token).device_name == "test"
    with pytest.raises(InvalidPin):
        svc.pair(pin, "otro")


def test_pin_caducado(monkeypatch):
    svc = PairingService(pin_ttl=120)
    pin, _ = svc.new_pin()
    import backend.app.services.pairing_service as mod

    real_time = mod.time.time
    monkeypatch.setattr(mod.time, "time", lambda: real_time() + 121)
    with pytest.raises(InvalidPin):
        svc.pair(pin, "test")


def test_bloqueo_tras_intentos_fallidos():
    svc = PairingService(max_attempts=5)
    pin, _ = svc.new_pin()
    wrong = "000000" if pin != "000000" else "111111"
    for _ in range(5):
        with pytest.raises(InvalidPin):
            svc.pair(wrong, "x")
    with pytest.raises(PairingLocked):
        svc.pair("123456", "x")


def test_revocar_token():
    svc = PairingService()
    pin, _ = svc.new_pin()
    token = svc.pair(pin, "test")
    svc.revoke(token)
    assert svc.validate(token) is None

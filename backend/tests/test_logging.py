import logging

from backend.app.core import _redact_tokens


def test_el_registro_de_accesos_no_guarda_tokens():
    rec = logging.LogRecord("uvicorn.access", logging.INFO, "", 0, '%s - "%s %s HTTP/%s" %d', (
        "192.168.0.14:5000", "GET", "/ws/remote?token=abc123SECRETO&x=1", "1.1", 101), None)
    _redact_tokens(rec)
    assert "abc123SECRETO" not in rec.getMessage()
    assert "token=***" in rec.getMessage()

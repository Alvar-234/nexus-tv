"""Prueba 3 (v0.0): enviar una tecla desde el celular por HTTP.

Uso:  python spikes/03_remote_key.py
1. Abre Netflix con 01_edge_kiosk.py y reproduce algo.
2. En el celular (misma Wi-Fi) abre http://<ip-de-la-laptop>:8765/
3. Pulsa «Pausar»: Netflix debe recibir la tecla Espacio.

Si Windows pregunta por el firewall, permite solo redes privadas.
Esta prueba no tiene autenticación: úsala solo en tu red y ciérrala al acabar.
"""

import ctypes
import socket
import sys
from ctypes import wintypes
from pathlib import Path

import uvicorn
from fastapi import FastAPI
from fastapi.responses import HTMLResponse

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.app.services.win32_input import press_key  # noqa: E402

KEYS = {"space": "space", "left": "left", "right": "right", "up": "up", "down": "down", "enter": "enter", "escape": "escape"}

app = FastAPI()

PAGE = """<!doctype html><html lang="es"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Spike 03</title>
<style>body{font-family:system-ui;background:#111;color:#eee;display:grid;gap:12px;padding:24px}
button{font-size:28px;padding:24px;border-radius:16px;border:0;background:#2b6cb0;color:#fff}</style>
<button onclick="k('space')">Pausar / reproducir</button>
<button onclick="k('left')">⟵ 10 s</button><button onclick="k('right')">10 s ⟶</button>
<p id="r"></p>
<script>async function k(key){const r=await fetch('/key/'+key,{method:'POST'});document.getElementById('r').textContent=JSON.stringify(await r.json())}</script>
</html>"""


@app.get("/", response_class=HTMLResponse)
def index() -> str:
    return PAGE


@app.post("/key/{name}")
def key(name: str) -> dict:
    if name not in KEYS:
        return {"ok": False, "error": "tecla no permitida"}
    hwnd = ctypes.windll.user32.GetForegroundWindow()
    buf = ctypes.create_unicode_buffer(256)
    ctypes.windll.user32.GetWindowTextW(wintypes.HWND(hwnd), buf, 256)
    ok = press_key(KEYS[name])
    return {"ok": ok, "key": name, "ventana": buf.value}


def local_ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]


if __name__ == "__main__":
    print(f"Abre en el celular: http://{local_ip()}:8765/")
    uvicorn.run(app, host="0.0.0.0", port=8765)

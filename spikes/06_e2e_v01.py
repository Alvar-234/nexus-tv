"""Prueba de punta a punta de la v0.1 con el backend real y el escritorio real.

Requiere NEXUS TV en marcha (scripts/start.ps1). Hace de "teléfono": llama a la
IP de la laptop (no a 127.0.0.1), así que pasa por el token y el Origin igual
que la app Android. Abre YouTube y Netflix, vuelve al inicio por API y con
Ctrl + Alt + H, ajusta el volumen (y lo restaura) y cierra las apps.

Uso:  python spikes/06_e2e_v01.py
La prueba roba el foco ~1 min. El resultado queda en data/logs/spike06-<fecha>.json.
"""

from __future__ import annotations

import asyncio
import ctypes
import json
import socket
import sys
import time
from datetime import datetime
from pathlib import Path

import httpx
import websockets

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.services import window_service as ws  # noqa: E402
from backend.app.services.win32_input import INPUT, _key_event  # noqa: E402

CONFIG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
PORT = CONFIG["settings"]["server"]["port"]
STREAMING = CONFIG["settings"]["edge"]["user_data_dir"]
steps: list[dict] = []


def check(name: str, ok: bool, **detail: object) -> bool:
    steps.append({"step": name, "ok": bool(ok), **detail})
    extra = ", ".join(f"{k}={v}" for k, v in detail.items())
    print(f"[{'OK ' if ok else 'FALLA'}] {name}" + (f"  ({extra})" if extra else ""), flush=True)
    return ok


def lan_ip() -> str:
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.connect(("10.255.255.255", 1))
        return s.getsockname()[0]


def inject_hotkey() -> None:
    keys = [(0x11, False), (0x12, False), (0x48, False), (0x48, True), (0x12, True), (0x11, True)]
    arr = (INPUT * len(keys))(*[_key_event(vk, up) for vk, up in keys])
    ctypes.windll.user32.SendInput(len(keys), arr, ctypes.sizeof(INPUT))


def wait_status(phone: httpx.Client, pred, timeout: float = 6) -> dict:
    end = time.time() + timeout
    s = {}
    while time.time() < end:
        s = phone.get("/api/status").json()
        if pred(s):
            return s
        time.sleep(0.25)
    return s


async def ws_status(base: str, token: str, origin: str) -> dict:
    url = base.replace("http", "ws") + f"/ws/remote?token={token}"
    async with websockets.connect(url, origin=origin) as sock:
        return json.loads(await asyncio.wait_for(sock.recv(), 5))


async def ws_rejected(base: str, token: str, origin: str) -> bool:
    try:
        async with websockets.connect(base.replace("http", "ws") + f"/ws/remote?token={token}", origin=origin) as s:
            await asyncio.wait_for(s.recv(), 3)
        return False
    except Exception:
        return True


def main() -> None:
    local = httpx.Client(base_url=f"http://127.0.0.1:{PORT}", timeout=20)
    base = f"http://{lan_ip()}:{PORT}"
    try:
        local.get("/api/status").raise_for_status()
    except httpx.HTTPError:
        sys.exit("NEXUS TV no está en marcha: ejecuta scripts\\start.ps1")

    launcher_hwnd = 0
    for _ in range(40):
        launcher_hwnd = ws.LauncherWindow(CONFIG["settings"]["edge"]["launcher_user_data_dir"]).hwnd()
        if launcher_hwnd:
            break
        time.sleep(0.25)
    check("launcher en kiosco abierto", bool(launcher_hwnd), titulo=ws.find_by_title("NEXUS TV") is not None)
    fg = ws.foreground_root()
    if fg != launcher_hwnd:
        import win32gui

        print(f"AVISO: en primer plano está {win32gui.GetWindowText(fg)!r}, no el launcher. Si es un cuadro de "
              "Windows (Seguridad de Windows, UAC...), ciérralo: ninguna app puede quitarle el foco.")

    # Seguridad
    check("Origin ajeno desde loopback → 403",
          local.post("/api/input", json={"action": "up"}, headers={"Origin": "https://evil.example"}).status_code == 403)
    check("celular sin token → 401", httpx.get(f"{base}/api/status").status_code == 401)

    # Vinculación como el teléfono
    pin = local.post("/api/pairing/start").json()["pin"]
    r = httpx.post(f"{base}/api/pairing", json={"pin": pin, "device_name": "prueba e2e"})
    token = r.json().get("token", "")
    check("vinculación con PIN desde la IP de la red", r.status_code == 200 and bool(token))
    phone = httpx.Client(base_url=base, headers={"Authorization": f"Bearer {token}"}, timeout=30)
    status = asyncio.run(ws_status(base, token, base))
    check("WebSocket /ws/remote con token y Origin del backend", status.get("type") == "status")
    check("WebSocket con Origin ajeno rechazado", asyncio.run(ws_rejected(base, token, "https://evil.example")))
    apps = phone.get("/api/applications").json()
    check("lista de apps sin URLs", bool(apps) and all("url" not in a for a in apps), apps=len(apps))

    # Apps
    t = time.time()
    phone.post("/api/applications/youtube/launch")
    s = wait_status(phone, lambda s: s["active_app"] == "youtube")
    yt = ws.foreground_root()
    check("YouTube se abre y queda activa", s["active_app"] == "youtube", s=round(time.time() - t, 1))
    r = phone.post("/api/input", json={"action": "down"}).json()
    check("acción del celular va a la app activa", r.get("target") == "external", destino=r.get("target"))

    phone.post("/api/system/home")
    s = wait_status(phone, lambda s: s["active_app"] is None)
    check("Inicio por API: launcher al frente", s["active_app"] is None and ws.foreground_root() == launcher_hwnd)
    r = phone.post("/api/input", json={"action": "right"}).json()
    check("acción con el launcher al frente va al launcher", r.get("target") == "launcher", destino=r.get("target"))

    phone.post("/api/applications/netflix/launch")
    s = wait_status(phone, lambda s: s["active_app"] == "netflix")
    check("Netflix se abre y queda activa", s["active_app"] == "netflix")

    inject_hotkey()
    s = wait_status(phone, lambda s: s["active_app"] is None, 3)
    check("Ctrl+Alt+H desde Netflix: launcher al frente", ws.foreground_root() == launcher_hwnd)

    before = len(ws.profile_windows(STREAMING))
    phone.post("/api/applications/youtube/launch")
    s = wait_status(phone, lambda s: s["active_app"] == "youtube")
    check("relanzar YouTube reusa su ventana",
          s["active_app"] == "youtube" and ws.foreground_root() == yt and len(ws.profile_windows(STREAMING)) == before,
          ventanas=len(ws.profile_windows(STREAMING)))
    check("apps abiertas en el estado", sorted(s["open_apps"]) == ["netflix", "youtube"], abiertas=s["open_apps"])

    # Volumen (se restaura)
    original = s["volume"]
    if check("el estado incluye el volumen", original is not None, volumen=original):
        try:
            v = phone.post("/api/system/volume", json={"level": 20}).json()
            check("fijar volumen a 20", v["level"] == 20)
            v = phone.post("/api/input", json={"action": "vol_up"}).json()
            s = phone.get("/api/status").json()
            check("vol_up sube 2 puntos", v.get("target") == "volume" and s["volume"]["level"] == 22)
            v = phone.post("/api/system/volume", json={"muted": True}).json()
            check("silenciar", v["muted"] is True)
        finally:
            phone.post("/api/system/volume", json={"level": original["level"]})
            phone.post("/api/system/volume", json={"muted": original["muted"]})
            s = phone.get("/api/status").json()
            check("volumen restaurado", s["volume"]["level"] == original["level"] and s["volume"]["muted"] == original["muted"])

    # Cerrar
    phone.post("/api/applications/youtube/close")
    phone.post("/api/applications/netflix/close")
    s = wait_status(phone, lambda s: s["open_apps"] == [] and s["active_app"] is None)
    check("cerrar ambas apps vuelve al launcher", s["open_apps"] == [] and ws.foreground_root() == launcher_hwnd)
    time.sleep(3)
    check("sin ventanas del perfil de streaming", not ws.profile_windows(STREAMING))

    out = ROOT / "data" / "logs" / f"spike06-{datetime.now():%Y%m%d-%H%M%S}.json"
    out.write_text(json.dumps(steps, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"\n{sum(s['ok'] for s in steps)}/{len(steps)} comprobaciones correctas. Resultado en {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

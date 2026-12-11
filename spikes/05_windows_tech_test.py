"""Prueba 5 (v0.0): prueba técnica de ventanas en Windows.

Valida de punta a punta lo que la v0.1 necesita del sistema operativo:

  1. Launcher: el build de Vue (frontend/dist) servido en local y abierto en
     Edge --kiosk con su propio perfil (C:\\nexus-tv\\launcher-profile).
  2. Netflix y Crunchyroll en Edge --app con el perfil de streaming
     (C:\\nexus-tv\\edge-profile), separado del launcher y del Edge personal.
  3. Volver al launcher desde una app (a) por API, desde un proceso en segundo
     plano, y (b) con el atajo global Ctrl + Alt + H.
  4. Mandar teclas a la ventana activa con SendInput (se verifica con una página
     que escribe en su título cada tecla que recibe).
  5. Leer y ajustar el volumen del sistema con pycaw (se restaura al final).

Uso (desde la raíz, con el venv):
    python spikes/05_windows_tech_test.py            # prueba automática (~1 min)
    python spikes/05_windows_tech_test.py --manual 60
        # además deja el atajo activo 60 s para pulsarlo con el teclado físico

La prueba roba el foco durante ~1 minuto: no uses el teclado mientras corre.
Al terminar cierra las ventanas que abrió (WM_CLOSE) y restaura el volumen.
El resultado se guarda en data/logs/spike05-<fecha>.json.
"""

from __future__ import annotations

import argparse
import ctypes
import http.server
import json
import sys
import threading
import time
from ctypes import wintypes
from datetime import datetime
from pathlib import Path

import psutil
import win32api
import win32con
import win32gui
import win32process

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.services.win32_input import INPUT, _key_event, press_key  # noqa: E402

CONFIG = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
EDGE = CONFIG["settings"]["edge"]["path"]
STREAMING_PROFILE = Path(CONFIG["settings"]["edge"]["user_data_dir"])
LAUNCHER_PROFILE = Path(CONFIG["settings"]["edge"]["launcher_user_data_dir"])
DIST = ROOT / "frontend" / "dist"
PORT = 8799
APPS = {a["id"]: a["url"] for a in CONFIG["applications"]}

user32 = ctypes.windll.user32
user32.GetAncestor.restype = wintypes.HWND
user32.WindowFromPoint.restype = wintypes.HWND
GA_ROOT = 2
MOD_ALT, MOD_CONTROL, MOD_NOREPEAT = 0x0001, 0x0002, 0x4000
VK_CONTROL, VK_MENU, VK_H = 0x11, 0x12, 0x48
WM_HOTKEY, WM_QUIT = 0x0312, 0x0012
EDGE_FLAGS = ["--no-first-run", "--no-default-browser-check"]

KEYTEST_HTML = b"""<!doctype html><html lang="es"><meta charset="utf-8"><title>KEYTEST</title>
<body style="background:#111;color:#eee;font:32px system-ui;padding:48px">
<p>NEXUS TV - prueba de teclas</p><pre id="o"></pre>
<script>
const k = [];
addEventListener('keydown', e => {
  k.push(e.key === ' ' ? 'Space' : e.key); document.title = 'KEYTEST ' + k.join(',');
  document.getElementById('o').textContent = k.join('\\n'); e.preventDefault();
}, true);
</script></body></html>"""


# --------------------------------------------------------------------- informe
class Report:
    def __init__(self) -> None:
        self.steps: list[dict] = []
        self.t0 = time.perf_counter()

    def add(self, name: str, ok: bool, **detail: object) -> bool:
        step = {"step": name, "ok": ok, "t": round(time.perf_counter() - self.t0, 2), **detail}
        self.steps.append(step)
        extra = ", ".join(f"{k}={v}" for k, v in detail.items())
        print(f"[{'OK ' if ok else 'FALLA'}] {name}" + (f"  ({extra})" if extra else ""), flush=True)
        return ok


R = Report()


# --------------------------------------------------------------------- servidor
class Handler(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a, **k) -> None:
        super().__init__(*a, directory=str(DIST), **k)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.startswith("/keytest"):
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.end_headers()
            self.wfile.write(KEYTEST_HTML)
        else:
            super().do_GET()

    def log_message(self, *a: object) -> None:
        pass


# --------------------------------------------------------------------- ventanas
def profile_pids(profile: Path) -> set[int]:
    needle = str(profile).lower()
    pids = set()
    for p in psutil.process_iter(["name", "cmdline"]):
        try:
            if (p.info["name"] or "").lower() == "msedge.exe" and needle in " ".join(p.info["cmdline"] or []).lower():
                pids.add(p.pid)
        except (psutil.NoSuchProcess, psutil.AccessDenied):
            pass
    return pids


def edge_windows(profile: Path) -> dict[int, str]:
    """Ventanas principales de Edge que pertenecen a un perfil concreto."""
    pids = profile_pids(profile)
    found: dict[int, str] = {}

    def cb(hwnd: int, _: object) -> bool:
        if (
            win32gui.IsWindowVisible(hwnd)
            and win32gui.GetClassName(hwnd) == "Chrome_WidgetWin_1"
            and win32gui.GetWindow(hwnd, win32con.GW_OWNER) == 0
            and win32gui.GetWindowText(hwnd)
            and win32process.GetWindowThreadProcessId(hwnd)[1] in pids
        ):
            found[hwnd] = win32gui.GetWindowText(hwnd)
        return True

    win32gui.EnumWindows(cb, None)
    return found


def wait_new_window(profile: Path, before: set[int], timeout: float = 20) -> int | None:
    end = time.time() + timeout
    while time.time() < end:
        new = set(edge_windows(profile)) - before
        if new:
            return new.pop()
        time.sleep(0.2)
    return None


def fg_root() -> int:
    return user32.GetAncestor(user32.GetForegroundWindow(), GA_ROOT) or 0


def on_top(hwnd: int) -> bool:
    """La ventana es la que se ve en el centro de su monitor (no solo tiene el foco)."""
    mon = win32api.MonitorFromWindow(hwnd, win32con.MONITOR_DEFAULTTONEAREST)
    left, top, right, bottom = win32api.GetMonitorInfo(mon)["Monitor"]
    pt = wintypes.POINT((left + right) // 2, (top + bottom) // 2)
    return (user32.GetAncestor(user32.WindowFromPoint(pt), GA_ROOT) or 0) == hwnd


def wait_fg(hwnd: int, timeout: float = 1.5) -> bool:
    end = time.time() + timeout
    while time.time() < end:
        if fg_root() == hwnd:
            return True
        time.sleep(0.05)
    return False


def _send(*events: INPUT) -> int:
    arr = (INPUT * len(events))(*events)
    return user32.SendInput(len(events), arr, ctypes.sizeof(INPUT))


def focus(hwnd: int, only: str | None = None) -> str | None:
    """Intenta dar el foco con métodos de menor a mayor efecto secundario.

    Devuelve el nombre del método que funcionó o None.
    """
    if win32gui.IsIconic(hwnd):
        win32gui.ShowWindow(hwnd, win32con.SW_RESTORE)

    def plain() -> None:
        user32.SetForegroundWindow(hwnd)

    def alt() -> None:
        # Una pulsación inyectada concede al proceso el derecho a cambiar el foco.
        _send(_key_event(VK_MENU, up=False), _key_event(VK_MENU, up=True))
        user32.SetForegroundWindow(hwnd)

    def attach() -> None:
        cur = win32api.GetCurrentThreadId()
        fg_thread = win32process.GetWindowThreadProcessId(user32.GetForegroundWindow())[0]
        user32.AttachThreadInput(cur, fg_thread, True)
        try:
            user32.BringWindowToTop(hwnd)
            user32.SetForegroundWindow(hwnd)
        finally:
            user32.AttachThreadInput(cur, fg_thread, False)

    for name, fn in (("plain", plain), ("alt", alt), ("attach", attach)):
        if only and name != only:
            continue
        fn()
        if wait_fg(hwnd, 0.8):
            return name
    return None


# --------------------------------------------------------------------- atajo
class Hotkey:
    """Ctrl + Alt + H con RegisterHotKey en un hilo con su bucle de mensajes."""

    def __init__(self, on_trigger) -> None:
        self.on_trigger = on_trigger
        self.registered = threading.Event()
        self.failed = threading.Event()
        self.fired: list[dict] = []
        self.thread_id = 0
        threading.Thread(target=self._run, daemon=True).start()

    def _run(self) -> None:
        self.thread_id = win32api.GetCurrentThreadId()
        if not user32.RegisterHotKey(None, 1, MOD_CONTROL | MOD_ALT | MOD_NOREPEAT, VK_H):
            self.failed.set()
            return
        self.registered.set()
        msg = wintypes.MSG()
        try:
            while user32.GetMessageW(ctypes.byref(msg), None, 0, 0) > 0:
                if msg.message == WM_HOTKEY:
                    t = time.perf_counter()
                    method = self.on_trigger()
                    self.fired.append({"method": method, "ms": round((time.perf_counter() - t) * 1000)})
        finally:
            user32.UnregisterHotKey(None, 1)

    def stop(self) -> None:
        if self.thread_id:
            user32.PostThreadMessageW(self.thread_id, WM_QUIT, 0, 0)


def inject_hotkey() -> int:
    return _send(
        _key_event(VK_CONTROL, False),
        _key_event(VK_MENU, False),
        _key_event(VK_H, False),
        _key_event(VK_H, True),
        _key_event(VK_MENU, True),
        _key_event(VK_CONTROL, True),
    )


# --------------------------------------------------------------------- volumen
def volume_test() -> None:
    try:
        from pycaw.pycaw import AudioUtilities
    except ImportError:
        R.add("pycaw instalado", False, detail="pip install pycaw")
        return
    dev = AudioUtilities.GetSpeakers()
    ev = dev.EndpointVolume
    original, muted = ev.GetMasterVolumeLevelScalar(), ev.GetMute()
    R.add("pycaw: leer volumen", True, device=dev.FriendlyName, level=round(original * 100), muted=bool(muted))
    target = 0.25 if abs(original - 0.25) > 0.05 else 0.35
    try:
        ev.SetMasterVolumeLevelScalar(target, None)
        time.sleep(0.2)
        got = ev.GetMasterVolumeLevelScalar()
        R.add("pycaw: ajustar volumen", abs(got - target) < 0.01, pedido=round(target * 100), leido=round(got * 100),
              mute_intacto=ev.GetMute() == muted)
        step = 0.02  # el mismo paso que vol_up / vol_down
        ev.SetMasterVolumeLevelScalar(min(1.0, got + step), None)
        R.add("pycaw: paso vol_up (+2)", round(ev.GetMasterVolumeLevelScalar() * 100) == round((got + step) * 100))
    finally:
        ev.SetMasterVolumeLevelScalar(original, None)
        ev.SetMute(muted, None)
        R.add("pycaw: volumen restaurado", abs(ev.GetMasterVolumeLevelScalar() - original) < 0.01)


# --------------------------------------------------------------------- limpieza
def close_profile_windows(profile: Path) -> None:
    for hwnd in edge_windows(profile):
        win32gui.PostMessage(hwnd, win32con.WM_CLOSE, 0, 0)
    end = time.time() + 8
    while time.time() < end and profile_pids(profile):
        time.sleep(0.25)
    leftovers = profile_pids(profile)
    for pid in leftovers:
        try:
            psutil.Process(pid).kill()
        except psutil.NoSuchProcess:
            pass
    R.add(f"cerrar {profile.name} con WM_CLOSE", not leftovers, procesos_forzados=len(leftovers))


# --------------------------------------------------------------------- prueba
def main() -> None:
    import subprocess

    ap = argparse.ArgumentParser()
    ap.add_argument("--manual", type=int, default=0, help="segundos para probar el atajo con el teclado físico")
    args = ap.parse_args()

    if not DIST.exists():
        sys.exit("Falta frontend/dist: ejecuta `npm run build` en frontend/")
    if profile_pids(STREAMING_PROFILE) or profile_pids(LAUNCHER_PROFILE):
        sys.exit("Ya hay un Edge abierto con los perfiles de NEXUS TV; ciérralo antes de la prueba.")

    server = http.server.ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    base = f"http://127.0.0.1:{PORT}"

    def edge(profile: Path, *extra: str) -> subprocess.Popen:
        return subprocess.Popen([EDGE, f"--user-data-dir={profile}", *EDGE_FLAGS, *extra], shell=False)

    launcher_hwnd = 0
    windows: dict[str, int] = {}

    def go_home() -> str | None:
        return focus(launcher_hwnd)

    hotkey = Hotkey(go_home)
    try:
        # 1. Launcher en kiosco
        t = time.perf_counter()
        edge(LAUNCHER_PROFILE, "--kiosk", f"{base}/", "--edge-kiosk-type=fullscreen")
        launcher_hwnd = wait_new_window(LAUNCHER_PROFILE, set()) or 0
        R.add("launcher: Edge --kiosk abre el build", bool(launcher_hwnd),
              titulo=win32gui.GetWindowText(launcher_hwnd) if launcher_hwnd else None,
              ms=round((time.perf_counter() - t) * 1000))
        if not launcher_hwnd:
            return
        time.sleep(2)
        if fg_root() != launcher_hwnd:
            R.add("launcher: toma el foco al abrir", False, metodo=focus(launcher_hwnd))
        else:
            R.add("launcher: toma el foco al abrir", True)
        R.add("launcher: título contiene 'NEXUS TV'", "NEXUS TV" in win32gui.GetWindowText(launcher_hwnd))

        hotkey.registered.wait(2)
        if not R.add("atajo Ctrl+Alt+H registrado", hotkey.registered.is_set()):
            print("  Otra aplicación usa Ctrl+Alt+H; elige otra combinación en config.json")

        # 2. Abrir apps con perfil propio (desde un proceso en segundo plano, como el backend)
        def open_app(app_id: str, url: str) -> int:
            before = set(edge_windows(STREAMING_PROFILE))
            t = time.perf_counter()
            proc = edge(STREAMING_PROFILE, f"--app={url}", "--start-maximized")
            hwnd = wait_new_window(STREAMING_PROFILE, before) or 0
            ms = round((time.perf_counter() - t) * 1000)
            time.sleep(1.5)
            exited = proc.poll() is not None
            R.add(f"{app_id}: Edge --app abre ventana con el perfil de streaming", bool(hwnd), ms=ms,
                  popen_terminado=exited, pid_popen_es_navegador=proc.pid in profile_pids(STREAMING_PROFILE))
            if not hwnd:
                return 0
            fg_alone = fg_root() == hwnd
            method = "propio" if fg_alone else focus(hwnd)
            R.add(f"{app_id}: queda en primer plano", method is not None, metodo=method, visible_arriba=on_top(hwnd))
            windows[app_id] = hwnd
            return hwnd

        netflix = open_app("netflix", APPS["netflix"])

        # 3a. Volver al launcher por API (sin atajo: proceso sin derecho de foco)
        if netflix:
            method = focus(launcher_hwnd)
            R.add("home por API: launcher al frente", method is not None, metodo=method, visible_arriba=on_top(launcher_hwnd))
            method = focus(netflix)
            R.add("volver a una app ya abierta (sin relanzar)", method is not None, metodo=method)

        # 3b. Volver al launcher con el atajo global
        def hotkey_home(origen: str) -> None:
            if not hotkey.registered.is_set():
                return
            n = len(hotkey.fired)
            inject_hotkey()
            end = time.time() + 2
            while time.time() < end and len(hotkey.fired) == n:
                time.sleep(0.05)
            fired = hotkey.fired[n] if len(hotkey.fired) > n else None
            ok = fired is not None and wait_fg(launcher_hwnd)
            R.add(f"Ctrl+Alt+H desde {origen}: launcher al frente", ok,
                  evento=fired, visible_arriba=on_top(launcher_hwnd))

        if netflix:
            hotkey_home("Netflix")

        crunchy = open_app("crunchyroll", APPS["crunchyroll"])
        if crunchy:
            hotkey_home("Crunchyroll")

        # 4. Mandar teclas a la ventana activa
        keytest = open_app("keytest", f"{base}/keytest")
        if keytest:
            time.sleep(1)
            if fg_root() == keytest:
                for name in ("up", "down", "left", "right", "enter", "escape", "space"):
                    press_key(name)
                    time.sleep(0.12)
                time.sleep(0.5)
                title = win32gui.GetWindowText(keytest)
                expected = "ArrowUp,ArrowDown,ArrowLeft,ArrowRight,Enter,Escape,Space"
                R.add("SendInput: la ventana activa recibe las 7 teclas", expected in title, titulo=title)
            else:
                R.add("SendInput: la ventana activa recibe las 7 teclas", False, detail="keytest sin foco")
            hotkey_home("una ventana --app tras recibir teclas")
            # El truco de Alt no debe dejar a Edge en modo menú ni colarse como tecla.
            method = focus(keytest, only="alt")
            before = win32gui.GetWindowText(keytest)
            press_key("down")
            time.sleep(0.4)
            after = win32gui.GetWindowText(keytest)
            R.add("foco con Alt: la siguiente tecla llega a la página", method == "alt" and after == before + ",ArrowDown",
                  titulo=after[-40:])
            hotkey_home("la ventana enfocada con Alt")

        # 5. Volumen
        volume_test()

        # 6. Prueba manual del atajo
        if args.manual and hotkey.registered.is_set():
            n = len(hotkey.fired)
            print(f"\nPrueba manual: abre una app (Alt+Tab) y pulsa Ctrl+Alt+H. Tienes {args.manual} s...")
            if crunchy:
                focus(crunchy)
            time.sleep(args.manual)
            R.add("Ctrl+Alt+H con el teclado físico", len(hotkey.fired) > n, pulsaciones=len(hotkey.fired) - n,
                  eventos=hotkey.fired[n:])
    finally:
        hotkey.stop()
        close_profile_windows(STREAMING_PROFILE)
        close_profile_windows(LAUNCHER_PROFILE)
        server.shutdown()
        out = ROOT / "data" / "logs" / f"spike05-{datetime.now():%Y%m%d-%H%M%S}.json"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_text(json.dumps(R.steps, ensure_ascii=False, indent=2), encoding="utf-8")
        ok = sum(s["ok"] for s in R.steps)
        print(f"\n{ok}/{len(R.steps)} comprobaciones correctas. Resultado en {out.relative_to(ROOT)}")


if __name__ == "__main__":
    main()

"""Cierra con WM_CLOSE las ventanas de Edge de los perfiles de NEXUS TV.

Lo usa stop.ps1: cerrar así (y no matando el proceso) evita que Edge muestre
"Restaurar páginas" en el siguiente arranque (resultado de spikes/05).
"""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from backend.app.services import window_service as ws  # noqa: E402

edge = json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))["settings"]["edge"]
profiles = [p for p in (edge.get("user_data_dir"), edge.get("launcher_user_data_dir")) if p]

for profile in profiles:
    for win in ws.profile_windows(profile):
        ws.close_window(win.hwnd)

end = time.monotonic() + 8
while time.monotonic() < end and any(ws.profile_pids(p) for p in profiles):
    time.sleep(0.25)
left = sorted(pid for p in profiles for pid in ws.profile_pids(p))
print("Edge cerrado." if not left else f"Procesos de Edge que siguen abiertos: {left}")

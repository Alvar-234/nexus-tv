"""Prueba 1 (v0.0): abrir Netflix en Edge en modo kiosco desde Python.

Uso:  python spikes/01_edge_kiosk.py [url]
Para salir del modo kiosco: Alt + F4.
"""

import subprocess
import sys

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"
PROFILE = r"--user-data-dir=C:\nexus-tv\edge-profile"

url = sys.argv[1] if len(sys.argv) > 1 else "https://www.netflix.com"

proc = subprocess.Popen([
    EDGE,
    "--kiosk", url,
    "--edge-kiosk-type=fullscreen",
    PROFILE,
])
print(f"Edge lanzado (pid {proc.pid}) con {url}")

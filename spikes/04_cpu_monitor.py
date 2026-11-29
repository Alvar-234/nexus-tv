"""Prueba 4 (v0.0): medir el uso de CPU con un video de YouTube a 1080p.

Uso:  python spikes/04_cpu_monitor.py [segundos]
Reproduce un video a 1080p en Edge y deja correr el script (60 s por defecto).
Si la CPU se mantiene alta, revisa que AV1 esté desactivado en
YouTube > Configuración > Reproducción y rendimiento.
"""

import statistics
import sys
import time

import psutil

duration = int(sys.argv[1]) if len(sys.argv) > 1 else 60
samples: list[float] = []
edge_samples: list[float] = []

edge_procs = [p for p in psutil.process_iter(["name"]) if (p.info["name"] or "").lower() == "msedge.exe"]
for p in edge_procs:
    p.cpu_percent(None)  # primera lectura de referencia

print(f"Midiendo durante {duration} s ({len(edge_procs)} procesos de Edge)...")
end = time.time() + duration
while time.time() < end:
    total = psutil.cpu_percent(interval=1)
    edge = 0.0
    for p in edge_procs:
        try:
            edge += p.cpu_percent(None)
        except psutil.NoSuchProcess:
            pass
    edge /= psutil.cpu_count() or 1
    samples.append(total)
    edge_samples.append(edge)
    print(f"\rCPU total {total:5.1f} %  |  Edge {edge:5.1f} %", end="")

print("\n\nResultado")
print(f"  CPU total  media {statistics.mean(samples):.1f} %  máx {max(samples):.1f} %")
print(f"  Edge       media {statistics.mean(edge_samples):.1f} %  máx {max(edge_samples):.1f} %")

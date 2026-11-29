# Spikes — v0.0 (prueba de concepto)

Antes de diseñar la interfaz hay que comprobar que Windows permite controlar el foco, volver al launcher y enviar teclas a aplicaciones externas.

Todas las pruebas se ejecutan desde la raíz del repositorio con el entorno virtual activo (`.\.venv\Scripts\Activate.ps1`).

| # | Script | Qué valida | Resultado |
|---|--------|------------|-----------|
| 1 | `01_edge_kiosk.py` | Abrir Netflix en Edge en modo kiosco desde Python | ☐ |
| 2 | `02_global_hotkey.py` | Atajo global (Ctrl + Alt + Inicio) que devuelve el foco a otra ventana | ☐ |
| 3 | `03_remote_key.py` | Enviar Espacio desde el celular por HTTP y que Netflix pause | ☐ |
| 4 | `04_cpu_monitor.py` | Uso de CPU con YouTube a 1080p (AV1 desactivado) | ☐ |

**Criterio para avanzar:** las tres primeras pruebas funcionan. Si falla alguna, se evalúa AutoHotkey o Tauri antes de seguir.

Anota aquí lo que observes (resolución, CPU, comportamiento del foco) para la v0.2.

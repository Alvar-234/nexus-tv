# Spikes — v0.0 (prueba de concepto)

Antes de diseñar la interfaz hay que comprobar que Windows permite controlar el foco, volver al launcher y enviar teclas a aplicaciones externas.

Todas las pruebas se ejecutan desde la raíz del repositorio con el entorno virtual activo (`.\.venv\Scripts\Activate.ps1`).

| # | Script | Qué valida | Resultado |
|---|--------|------------|-----------|
| 1 | `01_edge_kiosk.py` | Abrir Netflix en Edge en modo kiosco desde Python | ☐ |
| 2 | `02_global_hotkey.py` | Atajo global (Ctrl + Alt + Inicio) que devuelve el foco a otra ventana | ☐ |
| 3 | `03_remote_key.py` | Enviar Espacio desde el celular por HTTP y que Netflix pause | ☐ |
| 4 | `04_cpu_monitor.py` | Uso de CPU con YouTube a 1080p (AV1 desactivado) | ☐ |
| 6 | `06_e2e_v01.py` | Punta a punta con el backend real, haciendo de teléfono: seguridad, apps, inicio, atajo, volumen y cierre | Seguridad y volumen ✅; foco sin validar (un cuadro de Windows Hello estaba al frente) |
| 5 | `05_windows_tech_test.py` | Prueba técnica completa y automática: launcher en `--kiosk`, Netflix y Crunchyroll en `--app` con perfil propio, Ctrl + Alt + H, teclas a la ventana activa y volumen con pycaw | ✅ 24/24 (3 corridas, 11-dic-2026) |

Las pruebas 1–3 quedan cubiertas por la 5, que además se verifica sola. La 2 y la 3 se conservan como referencia (la 2 usa el atajo antiguo, Ctrl + Alt + Inicio).

### Resultado de la prueba 5 (11-dic-2026, laptop sin televisor)

- Launcher (build de Vue) en Edge `--kiosk`: abre en ~1 s y toma el foco. El kiosco de Edge es siempre InPrivate.
- Netflix y Crunchyroll en Edge `--app` (perfil `C:\nexus-tv\edge-profile`): abren en 0,3–1,7 s, en primer plano y visibles.
- A partir de la segunda app, el proceso lanzado termina al pasar la URL al Edge ya abierto: hay que seguir ventanas (`hwnd`), no PIDs.
- Ctrl + Alt + H devuelve el launcher al frente en < 100 ms desde cualquier app.
- Por API (proceso en segundo plano), volver a una app ya abierta necesita el truco de la pulsación de Alt; no afecta a la siguiente tecla.
- SendInput: llegan flechas, Enter, Esc y Espacio a la ventana activa.
- pycaw: lee y fija el volumen sin quitar el silencio; se restaura al terminar.
- WM_CLOSE cierra ambos perfiles sin forzar procesos.

Pendiente: pulsar el atajo con el teclado físico (`--manual 60`), repetir con el televisor como única pantalla y la prueba 4.

**Criterio para avanzar:** la prueba 5 pasa completa (cumplido). Si fallara, se evaluaría AutoHotkey o Tauri antes de seguir.

Anota aquí lo que observes (resolución, CPU, comportamiento del foco) para la v0.1. El JSON de cada corrida queda en `data/logs/spike05-*.json`.

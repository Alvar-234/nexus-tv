# NEXUS TV

Convierte un televisor con HDMI en un centro de entretenimiento controlado desde una laptop con Windows 11: launcher propio para ver a distancia, servicios de streaming en Edge, reproducción local con MPV + Jellyfin y control desde teclado, mando o celular.

![Arquitectura](docs/arquitectura.png)

El backend en FastAPI es el único componente que habla con Windows: los clientes (launcher, celular, teclado/mando) le envían acciones normalizadas y él decide qué aplicación, ventana o reproductor las recibe.

- Documento de diseño completo: [docs/architecture.md](docs/architecture.md)
- Referencia de la API: [docs/api.md](docs/api.md)

## Estado

| Versión | Contenido | Estado |
|---|---|---|
| **v0.0** | Prueba de concepto: foco, atajo global y envío de teclas ([spikes/](spikes/)) | ⏳ En curso |
| v0.1 | Launcher Vue 3 navegable sin mouse | Base creada |
| v0.2 | Registro de aplicaciones, Edge con perfil dedicado, atajo global | Base creada |
| v0.3 | Control remoto web con QR, PIN y token | Base creada |
| v0.4 | MPV + Jellyfin | Esqueleto |
| v1.0 | Inicio automático, recuperación ante errores, pruebas de 4 h | Pendiente |

## Estructura

```
nexus-tv/
├── frontend/   # Launcher (Vue 3 + TypeScript + Vite)
├── remote/     # Control del celular (página ligera servida por el backend)
├── backend/    # FastAPI: servicios de apps, ventanas, atajo, entrada, vinculación, MPV, Jellyfin
├── config/     # config.json: aplicaciones y ajustes (único archivo de configuración)
├── data/       # cache/ y logs/ (no se versionan)
├── scripts/    # start.ps1, stop.ps1, install-autostart.ps1
├── spikes/     # Pruebas de concepto de la v0.0
└── docs/       # Arquitectura y API
```

## Puesta en marcha (PowerShell)

Requisitos: Python 3.11+, Node.js 20+, Microsoft Edge. MPV y Jellyfin no hacen falta hasta la v0.4.

```powershell
# Backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt

# Launcher
cd frontend; npm install; cd ..
```

### 1. Empezar por la v0.0

```powershell
python spikes\01_edge_kiosk.py
python spikes\02_global_hotkey.py "Bloc de notas"
python spikes\03_remote_key.py
python spikes\04_cpu_monitor.py
```

Detalles y criterio para avanzar en [spikes/README.md](spikes/README.md).

### 2. Desarrollo

```powershell
# Terminal 1: backend
uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload

# Terminal 2: launcher con recarga en caliente (http://localhost:5173)
cd frontend; npm run dev
```

- Control remoto: en el launcher, **Configuración → Mostrar código QR y PIN** y escanéalo con el celular (misma Wi-Fi).
- Volver al launcher desde cualquier app: **Ctrl + Alt + Inicio**.

### 3. Modo TV

```powershell
cd frontend; npm run build; cd ..
.\scripts\start.ps1          # backend + launcher en Edge kiosco
.\scripts\stop.ps1
.\scripts\install-autostart.ps1   # arrancar al iniciar sesión
```

### Tests

```powershell
pytest backend\tests
cd frontend; npm run build   # incluye la comprobación de tipos
```

## Seguridad

- Solo red local: regla del Firewall de Windows limitada al perfil **privado**; ningún puerto en el router.
- El celular se vincula con un PIN de 6 dígitos (caduca a los 2 min, bloqueo tras 5 intentos) y recibe un token revocable.
- Solo se aceptan acciones normalizadas e IDs registrados: nunca rutas, URLs ni comandos del cliente.
- `subprocess` sin `shell=True` y nada se ejecuta como administrador.
- Las contraseñas de streaming viven en el perfil dedicado de Edge; la clave de Jellyfin, en la variable de entorno `JELLYFIN_API_KEY`.

Regla de firewall sugerida (como administrador, una sola vez):

```powershell
New-NetFirewallRule -DisplayName "NEXUS TV" -Direction Inbound -Protocol TCP -LocalPort 8000 -Profile Private -Action Allow
```

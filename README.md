# NEXUS TV

Convierte un televisor con HDMI en un centro de entretenimiento controlado desde una laptop con Windows 11: launcher propio para ver a distancia, servicios de streaming en Edge, reproducción local con MPV + Jellyfin y control desde teclado, mando o celular.

![Arquitectura](docs/arquitectura.png)

El backend en FastAPI es el único componente que habla con Windows: los clientes (launcher, celular, teclado/mando) le envían acciones normalizadas y él decide qué aplicación, ventana o reproductor las recibe.

- Documento de diseño completo: [docs/architecture.md](docs/architecture.md)
- Referencia de la API: [docs/api.md](docs/api.md)

## Estado

| Versión | Contenido | Estado |
|---|---|---|
| v0.0 | Prueba técnica: ventanas, foco, Ctrl + Alt + H, teclas y volumen ([spikes/](spikes/)) | ✅ 24/24 (faltan 3 comprobaciones manuales) |
| **v0.1** | Launcher en el televisor: kiosco, 11 apps en Edge `--app`, atajo, volumen y configuración de Windows | ⏳ Código hecho; faltan las pruebas con el televisor ([estado](docs/architecture.md)) |
| v0.2 | Control remoto: web con QR, PIN y token, y app Android (`nexus-tv-android`) | Web: base creada · Android: 0.1.0 |
| v0.3 | MPV + Jellyfin | Esqueleto |
| v1.0 | Recuperación ante errores, pruebas de 4 h | Pendiente |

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

## Uso rápido

Doble clic en **`Iniciar NEXUS TV.cmd`** (en la raíz del proyecto). La primera vez prepara todo: crea el entorno de Python, instala dependencias y compila el launcher, y tarda unos minutos. Después solo recompila si cambió el código del launcher y abre NEXUS TV en Edge a pantalla completa. Para cerrarlo, doble clic en **`Detener NEXUS TV.cmd`**.

Requisitos: Python 3.11+, Node.js 20+ y Microsoft Edge. Para tenerlo en el escritorio, crea un acceso directo a `Iniciar NEXUS TV.cmd`; para que arranque solo al encender, ejecuta `scripts\install-autostart.ps1`.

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

### 1. Prueba técnica (v0.0)

```powershell
cd frontend; npm run build; cd ..
python spikes\05_windows_tech_test.py --manual 60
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
- Volver al launcher desde cualquier app: **Ctrl + Alt + H**.

### 3. Modo TV

```powershell
cd frontend; npm run build; cd ..
.\scripts\check-windows.ps1        # checklist de Windows (solo lee)
.\scripts\start.ps1                # backend + launcher en Edge kiosco
python spikes\06_e2e_v01.py         # prueba de punta a punta (con NEXUS TV en marcha)
.\scripts\stop.ps1                 # cierra Edge con WM_CLOSE y el backend
.\scripts\install-autostart.ps1    # arrancar al iniciar sesión
```

Las apps se configuran en `config/config.json` (`applications`): para quitar una, pon `"enabled": false`.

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

Para que el celular se conecte, la Wi-Fi de casa debe estar marcada como **privada** y debe existir la regla de firewall. Una sola vez, en PowerShell **como administrador** y desde la carpeta del proyecto:

```powershell
.\scripts\configure-network.ps1
```

Si la app dice "No se pudo conectar con el televisor", casi siempre es esto: en una red pública Windows bloquea las conexiones entrantes.

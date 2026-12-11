# NEXUS TV — Arquitectura y plan de desarrollo v2.3

Dec 11, 2026 · @Alvaro

## Cambios respecto a la versión 2.2

La versión 2.3 recoge lo construido de la v0.1 y la app Android.

| Área | Cambio |
|---|---|
| Aplicaciones | Catálogo de smart TV: YouTube, Netflix, Crunchyroll, Prime Video, Disney+, HBO Max, Apple TV+, Pluto TV, Twitch, Spotify y YouTube Music, con el color de cada servicio. |
| Aplicaciones | YouTube se abre en su web normal: la interfaz de TV (`youtube.com/tv`) se descarta (decisión D11). |
| Backend | Seguimiento de ventanas, cierre con WM_CLOSE, servicio de volumen con pycaw, validación de Origin y estado vigilado (D12). |
| API | `GET /api/applications` ya no publica URLs; el estado incluye `open_apps` y `volume`. |
| Launcher | Filas de inicio por tipo, apps abiertas, indicador de volumen en pantalla y teclas + / − al volumen del sistema. |
| Control remoto | App Android nativa en el repositorio `nexus-tv-android` (sección 7.6). |
| Pruebas | `spikes/06_e2e_v01.py`: prueba de punta a punta con el backend real (sección 13). |

## Cambios respecto a la versión 2.1

La versión 2.2 cierra la prueba técnica de ventanas en Windows (24 de 24 comprobaciones, tres corridas), fija las decisiones de arquitectura que quedaban abiertas y detalla el plan de la v0.1 con tiempos y criterios de terminado.

| Área | Cambio |
|---|---|
| Nombre | Un solo nombre: **NEXUS TV** (`nexus-tv` en carpetas, repositorio y paquete). Se retira "smart-tv-diy". |
| Launcher | FastAPI sirve el build de Vue y Edge lo abre en `--kiosk` con un perfil propio. Vite solo en desarrollo. |
| Aplicaciones | Netflix, Crunchyroll y demás se abren en Edge `--app` (ya no en kiosco) con el perfil de streaming. El manager sigue ventanas, no procesos. |
| Control | El atajo global pasa a **Ctrl + Alt + H**. Volumen del sistema con pycaw. |
| Seguridad | La API recibe solo IDs registrados; token tras vincular con PIN; se valida el Origin del WebSocket y de las peticiones locales. |
| Plan | El control remoto va antes del reproductor. Las versiones se renumeran: v0.1 launcher en el televisor, v0.2 control remoto, v0.3 reproductor y biblioteca. |
| Plan | La configuración de Windows (autoarranque, suspensión, HDMI, notificaciones) pasa de la v1.0 a la v0.1. |
| Multimedia | Se confirma Jellyfin como única biblioteca; no habrá escáner propio. |
| Nuevo | Sección 13 con los resultados de la prueba técnica y sección 14 con el registro de decisiones. |

## 1. Descripción general

NEXUS TV convierte un televisor convencional con entrada HDMI en un centro de entretenimiento controlado desde una laptop con Windows 11. Ofrece una interfaz propia para ver a distancia, acceso a servicios de streaming, reproducción local y control desde teclado, mando o teléfono.

La solución es híbrida. Desarrolla sus propios módulos de interfaz, navegación, administración de aplicaciones y control, y se apoya en herramientas existentes (Edge, MPV y Jellyfin) para la reproducción y la biblioteca.

Propuesta de valor. Kodi o Jellyfin Media Player ya cubren buena parte de un centro multimedia. El valor de NEXUS TV está en tres piezas propias: un launcher unificado para servicios web y contenido local, un control remoto desde el celular que funciona también dentro de aplicaciones externas, y el aprendizaje que deja construirlo.

| Elemento | Valor |
|---|---|
| Nombre | NEXUS TV (`nexus-tv` en código, carpetas y rutas) |
| Equipo principal | Laptop Dell Inspiron 15 3525 con Windows 11, conectada por HDMI |
| Pantalla objetivo | Televisor convencional de 32 a 40 pulgadas |
| Enfoque | Software propio + aplicaciones web + multimedia local |

## 2. Objetivos

Objetivo general. Diseñar e implementar un entorno multimedia modular que se ejecute en una laptop con Windows 11 y se vea en un televisor por HDMI, con acceso centralizado a servicios web, contenido local y controles físicos y remotos.

Objetivos específicos

- Validar primero que Windows permite controlar el foco, volver al launcher y enviar teclas a aplicaciones externas. *(Cumplido en la v0.0, sección 13.)*
- Construir un launcher propio optimizado para televisión y navegación sin mouse.
- Integrar aplicaciones y servicios web mediante un administrador configurable.
- Desarrollar un control remoto web para teléfonos en la misma red local, que funcione también dentro de aplicaciones externas.
- Incorporar un reproductor local (MPV) controlado desde el backend.
- Integrar Jellyfin como biblioteca multimedia.
- Mantener una arquitectura modular que permita migrar los servicios a otro equipo.

## 3. Alcance y supuestos

- El hardware inicial es una Dell Inspiron 15 3525 (Ryzen serie 5000U, gráficos Radeon integrados) con Windows 11, conectada al televisor por HDMI.
- El proyecto empieza sin compras adicionales; el teclado de la laptop sirve para las primeras pruebas.
- El sistema funciona solo en la red local y no expone servicios a Internet.
- La reproducción de plataformas comerciales depende de su compatibilidad con el navegador, el DRM, los códecs y sus requisitos vigentes.
- La interfaz propia no sustituye las aplicaciones oficiales ni elimina las restricciones de los proveedores.
- El control remoto original del televisor queda fuera de alcance: las laptops no suelen ofrecer HDMI-CEC y requeriría un adaptador USB-CEC.

## 4. Arquitectura técnica

El backend en FastAPI es el único componente que habla con Windows: los clientes le envían acciones y él decide qué aplicación, ventana o reproductor las recibe.

![Arquitectura: 3 clientes, backend y 3 servicios externos](arquitectura.png)

Los tres clientes nunca controlan Edge ni MPV directamente; así, cambiar de Windows a otro sistema solo afecta a los servicios de ventanas, atajo, entrada y volumen.

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Presentación | Vue 3 + TypeScript, servido por FastAPI y abierto en Edge `--kiosk` | Launcher, vistas, tarjetas, foco y configuración. |
| Control remoto | Página web ligera servida por FastAPI en `/remote/` | Botones del celular y estado en tiempo real. |
| Servicios | FastAPI (REST + WebSocket) | Estado, aplicaciones, entrada, volumen, reproductor y biblioteca. |
| Sistema | Win32 (pywin32, ctypes) y pycaw | Ventanas, foco, atajo global, inyección de teclas y volumen. |
| Multimedia | MPV + Jellyfin | Reproducción local y biblioteca con metadatos. |
| Persistencia | config/config.json | Aplicaciones y preferencias. SQLite solo si hace falta historial o favoritos. |

### 4.1 Cómo se sirve y se abre el launcher

- En producción, FastAPI sirve el build de Vue (`frontend/dist`) en la raíz, `http://127.0.0.1:8000/`, y el control remoto en `/remote/`. El launcher y la API comparten origen, así que no hace falta CORS.
- `scripts/start.ps1` arranca el backend, espera a que `/api/status` responda y abre Edge con `--kiosk http://localhost:8000/ --edge-kiosk-type=fullscreen` y el perfil `C:\nexus-tv\launcher-profile`.
- El modo kiosco de Edge es siempre InPrivate (verificado en la v0.0): el launcher no guarda estado propio en `localStorage`; todo el estado vive en el backend.
- El backend identifica la ventana del launcher por el perfil de su proceso, no por el título.
- En desarrollo se usa `npm run dev` (Vite, puerto 5173) con proxy a la API; `start.ps1 -Dev` lo automatiza.
- No se usa Tauri ni Electron mientras Edge en kiosco cubra lo necesario (riesgo vigilado en la sección 16).

### 4.2 Flujo general

- El usuario pulsa un botón en el teclado, el mando o el celular.
- El cliente envía una acción normalizada al backend por HTTP o WebSocket.
- El Input Manager decide el destino según qué está en primer plano: el launcher, MPV o la aplicación externa. El volumen siempre va al servicio de volumen.
- El servicio correspondiente ejecuta la acción: abre una aplicación, inyecta una tecla, ajusta el volumen, controla MPV o consulta Jellyfin.
- El backend difunde el nuevo estado por WebSocket al launcher y al celular.

## 5. Integración de plataformas

Los servicios comerciales se abren en Microsoft Edge, que en Windows suele ofrecer el soporte de DRM más completo; Jellyfin y MPV se integran directamente.

| Servicio | Integración | Modalidad |
|---|---|---|
| YouTube | Sitio web; API oficial opcional para metadatos. | Edge `--app`. Desactivar AV1 en la configuración de reproducción de YouTube. |
| Netflix | Sitio oficial con sesión del usuario. | Edge `--app`; validar DRM y resolución. |
| Crunchyroll | Sitio oficial con sesión del usuario. | Edge `--app`; validar compatibilidad. |
| Prime Video | Sitio oficial. | Edge `--app`; validar DRM y resolución. |
| Disney+ | Sitio oficial. | Edge `--app`; validar DRM y resolución. |
| Jellyfin | API REST y biblioteca. | Integración propia; los streams se reproducen en MPV. |
| MPV | Interfaz IPC local (named pipe en Windows). | Integración propia con decodificación por hardware. |

No se garantiza que todos los servicios reproduzcan en cualquier navegador o resolución: depende de su DRM, navegador, sistema, códecs, región y suscripción. El proyecto no intentará eludir protecciones ni extraer streams protegidos. La resolución real de cada servicio se registra durante la v0.1.

## 6. Administrador de aplicaciones

El Application Manager solo lanza aplicaciones que estén en su registro; el cliente envía un identificador, nunca una URL ni un comando.

Cada entrada define identificador, nombre, tipo, URL, navegador, modo de apertura e icono. Los procesos se inician con subprocess y una lista de argumentos, sin shell=True.

Hay dos perfiles de Edge, ambos fuera del Edge personal:

| Perfil | Ruta | Uso |
|---|---|---|
| Launcher | `C:\nexus-tv\launcher-profile` | Solo la ventana en kiosco del launcher (InPrivate). |
| Streaming | `C:\nexus-tv\edge-profile` | Netflix, Crunchyroll, YouTube… Guarda las sesiones iniciadas. |

```
{
  "applications": [
    {
      "id": "netflix",
      "name": "Netflix",
      "type": "streaming",
      "url": "https://www.netflix.com",
      "browser": "edge",
      "mode": "app",
      "icon": "icons/netflix.png",
      "enabled": true
    }
  ],
  "settings": {
    "edge": {
      "path": "C:\\Program Files (x86)\\Microsoft\\Edge\\Application\\msedge.exe",
      "user_data_dir": "C:\\nexus-tv\\edge-profile",
      "launcher_user_data_dir": "C:\\nexus-tv\\launcher-profile"
    }
  }
}
```

| Modo | Comando de Edge | Uso |
|---|---|---|
| app | `msedge --user-data-dir=<streaming> --app=<url> --start-maximized` | Modo por defecto para todas las aplicaciones. |
| kiosk | `msedge --user-data-dir=<launcher> --kiosk <url> --edge-kiosk-type=fullscreen` | Solo para el launcher. |
| external | `msedge <url>` | Ventana normal, para depuración. |

Reglas que salen de la prueba técnica:

- Seguir ventanas, no procesos. Todas las apps comparten el proceso del perfil de streaming: a partir de la segunda, el proceso que lanza `subprocess` entrega la URL al Edge ya abierto y termina. El manager identifica la ventana nueva comparando las ventanas del perfil antes y después de lanzar, y guarda su `hwnd`.
- Reusar antes que relanzar. Si la app ya tiene ventana, se le da el foco en lugar de abrir otra.
- Cerrar con `WM_CLOSE` a la ventana, no matando el proceso, para que Edge no muestre "Restaurar páginas" en el siguiente arranque.

## 7. Sistema de control

Todas las entradas llegan a un solo Input Manager en el backend, que decide si la acción va al launcher, a MPV, al servicio de volumen o a la ventana activa.

### 7.1 Input Manager

- Vive solo en el backend (backend/app/services/input_manager.py). El frontend solo traduce teclas locales a eventos y los envía.
- Normaliza teclado, mando y celular en un conjunto fijo de acciones: up, down, left, right, select, back, home, play_pause, vol_up, vol_down.
- Para las apps web, el control remoto también envía puntero, clic, scroll, texto (hasta 64 caracteres imprimibles, sin modificadores) y borrar (decisión D13). Solo se aplican a la app de NEXUS TV en primer plano; el puntero no sale de su ventana y lo escrito no se registra.
- Cuando una aplicación externa tiene el foco, inyecta la tecla equivalente con SendInput de Win32. Verificado: Edge `--app` recibe flechas, Enter, Esc y Espacio.
- vol_up y vol_down no se inyectan como teclas multimedia: van al servicio de volumen (sección 7.3).
- Windows no permite inyectar teclas en ventanas que se ejecutan como administrador; ninguna aplicación se lanza elevada.

### 7.2 Atajo global y foco

Cuando Edge está en primer plano, el launcher no recibe teclas. Por eso el backend registra **Ctrl + Alt + H** con RegisterHotKey de Win32. Al pulsarlo, el backend devuelve el foco al launcher. El botón Inicio del celular y `POST /api/system/home` disparan la misma acción.

Se usa una combinación dedicada en lugar de la tecla Inicio, para no romper su uso dentro de las aplicaciones; H es una sola tecla también en teclados de laptop y mini teclados, donde Inicio suele requerir Fn. La combinación se cambia en `config.json` (`settings.hotkey`).

Windows restringe quién puede cambiar la ventana en primer plano. `window_service.focus()` prueba, en orden:

1. `SetForegroundWindow` directo. Basta desde el atajo global (Windows da el derecho de foco a quien recibe la pulsación).
2. Una pulsación inyectada de Alt y luego `SetForegroundWindow`. Hizo falta al volver a una app ya abierta desde un proceso en segundo plano (la API); no deja a Edge en modo menú.
3. `AttachThreadInput` con el hilo de la ventana activa, como último recurso.

### 7.3 Volumen

El volumen es uno solo, el del sistema, para todas las fuentes (Edge y, más adelante, MPV a 100 %). El servicio de volumen usa pycaw (`IAudioEndpointVolume` del dispositivo de salida predeterminado):

- Lee nivel y silencio para incluirlos en el estado que ven el launcher y el celular.
- Fija un nivel absoluto (0–100) o un paso de ±2 puntos para vol_up y vol_down.
- No usa las teclas multimedia de volumen: quitan el silencio sin avisar y muestran el indicador de Windows sobre la película.

### 7.4 Control físico

| Entrada | Acción |
|---|---|
| Flechas / cruceta del mando | Mover la selección |
| Enter / botón A | Seleccionar o confirmar |
| Esc / botón B | Regresar |
| Ctrl + Alt + H / botones View + Menu del mando | Volver al inicio desde cualquier aplicación |
| Espacio | Pausar o reproducir |
| + / − | Volumen del sistema |

Un mando de Xbox o compatible funciona sin costo mediante la Gamepad API del navegador dentro del launcher. Fuera del launcher, el backend lo lee con una biblioteca de Python como inputs o pygame. Más adelante se puede añadir un mini teclado inalámbrico o un air mouse HID.

### 7.5 Control desde el celular

Es una página web adaptable que el teléfono abre en la misma red Wi-Fi; no se instala como PWA, porque los service workers exigen HTTPS y la red local usa http://. Si más adelante se quiere instalar, se puede generar un certificado local con una herramienta como mkcert.

- El televisor muestra un código QR con la URL y un PIN de 6 dígitos.
- Tras validar el PIN, el backend emite un token de sesión que el teléfono guarda (sección 12).
- Botones direccionales, seleccionar, atrás, inicio, reproducción y volumen.
- Indicador de conexión, aplicación activa, volumen y estado del reproductor.
- Reconexión automática del WebSocket si se pierde la red.

### 7.6 App Android

Además de la página web, hay una app Android nativa (Kotlin + Jetpack Compose) en el repositorio privado `nexus-tv-android`. Usa la misma API y el mismo modelo de seguridad:

- Vincula escaneando el mismo QR y con el mismo PIN; guarda el token cifrado con el Android Keystore y sin copias de seguridad.
- Envía solo las diez acciones normalizadas e IDs publicados por el backend, validados antes de salir del teléfono.
- Abre el WebSocket con el token y, como Origin, el propio origen del backend; un cierre 1008 la devuelve a la pantalla de vincular.
- Solo se conecta a IPv4 privadas (10/8, 172.16/12, 192.168/16).
- Los botones de volumen del teléfono controlan el volumen del televisor.

GitHub Actions compila la app, ejecuta sus pruebas y el lint, y publica el APK de depuración en cada cambio.

## 8. Configuración de Windows y hardware

La laptop debe comportarse como un aparato: encender directo al launcher, no suspenderse durante una película y sacar audio por el televisor. Esta configuración forma parte de la v0.1 (sección 15), no del final del proyecto, porque afecta a todas las pruebas en el televisor.

### 8.1 Checklist de Windows (v0.1)

| # | Ajuste | Valor | Cómo se comprueba |
|---|---|---|---|
| W1 | Inicio automático | Tarea "NEXUS TV" del Programador de tareas al iniciar sesión, sin elevar (`scripts/install-autostart.ps1`) | Reiniciar: el launcher aparece en el televisor sin tocar nada. |
| W2 | Inicio de sesión | Sin pantalla de bloqueo al encender (inicio de sesión automático o Windows Hello con la tapa abierta) | Reiniciar y cronometrar hasta ver el launcher. |
| W3 | Suspensión y apagado de pantalla (conectada) | Nunca | `powercfg /query`; 30 min sin tocar con un video en pausa. |
| W4 | Al cerrar la tapa (conectada) | No hacer nada | Cerrar la tapa con el televisor encendido. |
| W5 | Pantalla | Solo segunda pantalla, 1920 × 1080 | Las ventanas de Edge se abren en el televisor. |
| W6 | Escalado y overscan | 150 % como punto de partida; "Just Scan", "Ajustar a pantalla" o 1:1 en el televisor | Los bordes de la zona segura del launcher se ven completos. |
| W7 | Salida de audio | Televisor (HDMI) como dispositivo predeterminado | El servicio de volumen informa el nombre del dispositivo HDMI. |
| W8 | Notificaciones | No molestar activado siempre; sin avisos de inicio de apps | No aparece ningún aviso durante 1 h de uso. |
| W9 | Windows Update | Horas activas en el horario de uso | Revisar la configuración. |
| W10 | Firewall | Puerto 8000 permitido solo en red privada; la Wi-Fi de casa marcada como privada | El celular abre `/remote/`; en red pública no. |

`scripts/check-windows.ps1` verifica lo que se puede leer desde PowerShell (tarea programada, `powercfg`, dispositivo de audio, notificaciones, regla de firewall) y marca como MANUAL lo que hay que revisar con el televisor. Solo lee; devuelve el número de fallos. En la laptop, el 11 de diciembre: W3 correcto; faltan W1 (tarea) y W10 (regla de firewall); W4, W7 y W8 por revisar.

Decodificación de video. Los gráficos Radeon de la serie Ryzen 5000U no decodifican AV1 por hardware. Si YouTube envía AV1, la CPU se satura y el video se entrecorta. Por eso se desactiva AV1 en la configuración de reproducción de YouTube y MPV usa hwdec=auto-safe (D3D11VA) para H.264, HEVC y VP9.

Temperatura. Con la tapa cerrada, la laptop debe quedar sobre una superficie dura y con las rejillas libres.

## 9. Diseño de interfaz para TV

La interfaz se diseña para leerse a 2 o 3 metros y manejarse solo con flechas.

- Zona segura: todo el contenido importante queda dentro de un margen del 5 % en cada borde (96 px horizontales y 54 px verticales a 1920 × 1080).
- Tipografía: texto de cuerpo de al menos 24 px y títulos de 36 px o más.
- Foco: el elemento seleccionado se distingue por escala, borde y brillo, nunca solo por color.
- Navegación espacial: un gestor de foco propio en modules/navigation calcula el vecino más cercano en cada dirección y recuerda la última posición de cada fila.
- Estructura: filas horizontales de tarjetas, como en las interfaces de TV comerciales; máximo dos niveles de profundidad.
- Atrás siempre funciona: Esc o B regresan un nivel; en la pantalla de inicio no cierran el launcher.
- Rendimiento: animaciones solo con transform y opacity, para mantener 60 fps en gráficos integrados.

## 10. Estructura del proyecto

La estructura separa el launcher, el control remoto y el backend; la configuración vive en un solo archivo, config/config.json, con las secciones applications y settings.

```
nexus-tv/
├── frontend/                 # Launcher (Vue 3 + TypeScript); el build lo sirve FastAPI
│   └── src/
│       ├── components/       # AppCard, MediaCard, NavigationBar
│       ├── views/            # Home, Apps, Library, Settings
│       ├── modules/
│       │   ├── navigation/   # Gestor de foco espacial
│       │   ├── gamepad/      # Gamepad API
│       │   └── player/
│       ├── services/         # api.ts, websocket.ts
│       └── App.vue
├── remote/                   # Control del celular (página ligera)
│   └── src/
├── backend/
│   └── app/
│       ├── api/
│       │   ├── routes/       # applications, player, media, system, pairing
│       │   └── websocket.py
│       ├── services/
│       │   ├── app_manager.py
│       │   ├── window_service.py   # Foco y ventanas (Win32)
│       │   ├── hotkey_service.py   # Atajo global
│       │   ├── input_manager.py    # Normalización e inyección de teclas
│       │   ├── volume_service.py   # Volumen del sistema (pycaw), v0.1
│       │   ├── pairing_service.py  # PIN, QR y tokens
│       │   ├── mpv_service.py
│       │   └── jellyfin_service.py
│       ├── models/
│       └── main.py
├── config/
│   └── config.json
├── data/
│   ├── cache/                # Imágenes de Jellyfin
│   └── logs/
├── scripts/
│   ├── start.ps1
│   ├── stop.ps1
│   ├── install-autostart.ps1
│   └── check-windows.ps1     # v0.1
├── spikes/                   # Pruebas de concepto de la v0.0
├── docs/
│   ├── architecture.md
│   └── api.md
└── README.md
```

Las rutas fuera del repositorio siguen el mismo nombre: `C:\nexus-tv\edge-profile` y `C:\nexus-tv\launcher-profile`, y la tarea programada se llama "NEXUS TV".

## 11. API

Todas las rutas, salvo `POST /api/pairing`, exigen el token de sesión o venir del launcher local (sección 12). La referencia completa está en [api.md](api.md).

| Método | Ruta | Propósito |
|---|---|---|
| GET | /api/status | Estado general: aplicación activa, volumen y reproductor. |
| POST | /api/pairing | Validar el PIN y emitir un token de sesión. |
| GET | /api/applications | Listar aplicaciones habilitadas. |
| POST | /api/applications/{id}/launch | Abrir (o enfocar, si ya está abierta) una aplicación registrada. |
| POST | /api/applications/{id}/close | Cerrar una aplicación registrada. |
| POST | /api/system/home | Volver al launcher (misma acción que el atajo global). |
| POST | /api/system/volume | Fijar `{level}` (0–100), `{delta}` o `{muted}`. |
| POST | /api/input | Enviar una acción normalizada (up, select, back…). |
| GET | /api/media | Consultar la biblioteca de Jellyfin. |
| POST | /api/player/play | Reproducir un medio por su media_id. |
| POST | /api/player/pause | Pausar o reanudar. |
| POST | /api/player/stop | Detener la reproducción. |
| POST | /api/player/seek | Cambiar la posición. |
| GET | /api/settings | Consultar la configuración visible (solo lectura). |
| WS | /ws/remote?token=… | Canal en tiempo real con el celular. |
| WS | /ws/launcher | Canal en tiempo real con el launcher (solo local). |

Regla de entrada: la API recibe solo IDs y valores de listas cerradas.

- Aplicaciones: un `id` que exista en `config.json` (formato `^[a-z0-9_-]{1,32}$`). Cualquier otro → 404.
- Acciones: uno de los diez valores normalizados. Cualquier otro → 422.
- Medios: un ID de elemento de Jellyfin; el backend construye la URL del stream para MPV.
- Nunca se aceptan rutas de archivo, URLs, argumentos de línea de comandos ni teclas arbitrarias. `config.json` no se modifica por la API.

## 12. Seguridad y privacidad

El backend puede abrir programas y enviar teclas, así que se trata como un servicio sensible aunque solo esté en la red local.

- Red: FastAPI escucha en la red local y una regla del Firewall de Windows limita el puerto 8000 al perfil de red privada. Ningún puerto se publica en el router.
- Vinculación: el PIN de 6 dígitos cambia en cada sesión de emparejamiento y caduca a los 2 minutos; tras 5 intentos fallidos se bloquea 5 minutos.
- Token: tras validar el PIN, el backend emite un token aleatorio de 256 bits. El celular lo envía en `Authorization: Bearer` y al abrir el WebSocket. Se puede revocar desde Configuración. Desde la v0.2 se guarda solo su hash en `data/`, para que reiniciar el backend no obligue a vincular de nuevo.
- Origin del WebSocket: `/ws/remote` solo acepta el origen que sirve `/remote/` (la propia laptop); `/ws/launcher` solo acepta conexiones de loopback con el origen del launcher. Origen distinto → cierre 1008.
- Peticiones locales: el launcher no usa token porque llega desde 127.0.0.1, pero eso no basta: cualquier página abierta en Edge (incluido el perfil de streaming) también sale desde 127.0.0.1. Una petición de loopback queda exenta de token solo si no trae cabecera Origin (herramientas locales) o si su Origin es el del launcher; con cualquier otro Origin → 403.
- Lista blanca: solo acciones normalizadas, IDs de aplicaciones registradas e IDs de medios (sección 11).
- Procesos: subprocess con lista de argumentos y sin shell=True; nada se ejecuta como administrador.
- Credenciales: las contraseñas de streaming no se guardan en el proyecto; cada plataforma gestiona su sesión en el perfil de streaming de Edge. La clave de API de Jellyfin vive en una variable de entorno, fuera del repositorio.
- Registro: los comandos remotos se anotan en data/logs con hora y dispositivo; los tokens nunca se escriben en los registros.

## 13. Resultados de la prueba técnica (v0.0)

`spikes/05_windows_tech_test.py` automatiza la prueba de ventanas y la verifica sin intervención: detecta cada ventana por el perfil de su proceso, comprueba qué ventana tiene el foco y cuál se ve en el centro de la pantalla, y abre una página de prueba que escribe en su título cada tecla que recibe. Resultado: **24 de 24 comprobaciones en tres corridas** (11 de diciembre de 2026, en la laptop sin televisor conectado).

| Prueba | Resultado |
|---|---|
| Launcher: build de Vue servido en local y abierto en Edge `--kiosk` con perfil propio | Abre en ~0,9–1,3 s y toma el foco. Kiosco = InPrivate. |
| Netflix y Crunchyroll en Edge `--app` con el perfil de streaming | Abren en 0,3–1,7 s y quedan en primer plano y visibles sin ayuda. |
| Proceso de la segunda app | El proceso lanzado termina al entregar la URL al Edge ya abierto: hay que seguir ventanas, no PIDs. |
| Volver al launcher con Ctrl + Alt + H (desde Netflix, Crunchyroll y la página de prueba) | El launcher vuelve al frente en menos de 100 ms con `SetForegroundWindow` directo. |
| Volver al launcher por API (proceso en segundo plano) | Funciona con `SetForegroundWindow` directo. |
| Volver a una app ya abierta por API | El método directo falla; funciona con la pulsación de Alt. La siguiente tecla llega bien a la página. |
| Mandar teclas a la ventana activa con SendInput | Llegan las 7: flechas, Enter, Esc y Espacio. |
| Volumen con pycaw | Lee dispositivo, nivel y silencio; fija nivel y pasos de 2 sin quitar el silencio; restaura el valor original. |
| Cierre con WM_CLOSE | Ambos perfiles se cierran sin forzar procesos. |

Pendiente para cerrar la v0.0 (primer bloque de la v0.1): pulsar Ctrl + Alt + H con el teclado físico (`--manual 60`), repetir la prueba con el televisor como única pantalla y medir la CPU con YouTube a 1080p (`spikes/04_cpu_monitor.py`).

### 13.1 Prueba de punta a punta de la v0.1

`spikes/06_e2e_v01.py` arranca con NEXUS TV en marcha (`start.ps1`) y hace de teléfono: llama a la IP de la laptop, no a 127.0.0.1, así que pasa por el token y el Origin igual que la app Android.

| Grupo | Resultado (11-dic-2026) |
|---|---|
| Seguridad: Origin ajeno desde loopback → 403, sin token → 401, vinculación con PIN, WebSocket con Origin ajeno rechazado, lista de apps sin URLs | Correcto |
| Volumen: leer, fijar, paso de vol_up, silenciar y restaurar | Correcto |
| Abrir, enfocar, volver al inicio y cerrar apps | Sin validar: un cuadro de "Seguridad de Windows" (Windows Hello, `PickerHost.exe`) ajeno a la prueba estaba en primer plano. Es una ventana protegida y ningún proceso puede quitarle el foco. |

Pendiente: cerrar ese cuadro y repetir la prueba. Ya avisa si en primer plano hay una ventana que no es del launcher. Se descartó un atajo interno (Ctrl + Alt + Shift + F24) para dar derecho de foco a la API: no estaba validado e inyectaba modificadores en la app activa. El foco en cascada de la sección 7.2 ya funcionó desde un proceso en segundo plano en la prueba técnica.

## 14. Registro de decisiones

| # | Decisión | Motivo | Consecuencia |
|---|---|---|---|
| D1 | Un solo nombre: NEXUS TV / `nexus-tv`. | Había dos ("smart-tv-diy" en el documento, `nexus-tv` en el código). | Se renombran las referencias del documento; las rutas de Windows usan `C:\nexus-tv\`. |
| D2 | FastAPI sirve el build de Vue y Edge lo abre en `--kiosk` con perfil propio. | Un solo proceso que arrancar, un solo origen (sin CORS) y nada que empaquetar. Validado en la v0.0. | Launcher sin estado local (kiosco InPrivate); Tauri queda como plan B. |
| D3 | Las apps se abren en Edge `--app` con un perfil de streaming separado. | Cada app es una ventana que se puede enfocar y cerrar; el kiosco solo para el launcher. | El manager sigue `hwnd`, reusa ventanas y cierra con WM_CLOSE. |
| D4 | Atajo global Ctrl + Alt + H y foco en cascada (directo → Alt → AttachThreadInput). | Una sola tecla más los modificadores; validado desde Edge. | `settings.hotkey.key = "h"`; `window_service.focus()` con los tres métodos. |
| D5 | Volumen del sistema con pycaw, uno solo para todo. | Control absoluto y lectura del nivel para el estado; sin efectos de las teclas multimedia. | Nuevo `volume_service.py` y `POST /api/system/volume`; MPV a 100 %. |
| D6 | La API recibe solo IDs registrados y acciones normalizadas; nunca rutas, URLs ni comandos. | El backend abre programas e inyecta teclas. | Validación por formato y por registro; `config.json` de solo lectura para la API. |
| D7 | Token tras vincular con PIN y validación del Origin en WebSocket y en peticiones locales. | Bloquea dispositivos no vinculados y páginas web que intenten usar la API desde 127.0.0.1. | Cambio en `deps.py` y `websocket.py` en la v0.1, con pruebas. |
| D8 | El control remoto va antes del reproductor. | Es lo que hace usable el sistema desde el sofá, también dentro de Netflix. | v0.2 control remoto, v0.3 reproductor y biblioteca. |
| D9 | Jellyfin como biblioteca; no habrá escáner propio. | Metadatos, carátulas y progreso sin código propio; dos fuentes duplicarían IDs y lógica. | Si Jellyfin resultara demasiado pesado, se reemplaza completo, nunca en paralelo. |
| D10 | La configuración de Windows entra en la v0.1. | Suspensión, HDMI y avisos afectan a todas las pruebas en el televisor. | Checklist W1–W10 con criterio de comprobación (sección 8.1). |
| D11 | Catálogo de smart TV en Edge `--app`; YouTube en su web normal, no en `youtube.com/tv`. | La interfaz de TV solo carga haciéndose pasar por un televisor; en las pruebas Google redirigió a la web de escritorio de forma intermitente. | Dentro de YouTube se navega con las teclas que inyecta el Input Manager. Un modo puntero en el control remoto queda en la lista de ideas (sección 20). |
| D13 | Controlar las apps web desde el celular: navegación espacial de Chromium, touchpad y texto. | Las webs de escritorio (YouTube, Netflix, Crunchyroll...) no se manejan con flechas como una TV: las flechas desplazan la página. | Edge se abre con `--enable-spatial-navigation` (las flechas saltan entre enlaces y botones). El control remoto añade puntero, clic, scroll, texto y borrar, solo dentro de la app de NEXUS TV en primer plano y con el puntero confinado a su ventana. Atrás = página anterior; reproducir/pausar = tecla multimedia. Validado en Edge real (spikes, 11-dic-2026). |
| D12 | El backend vigila el estado cada segundo y lo difunde solo si cambia. | El atajo global, Alt + F4 o el volumen de Windows cambian el estado sin pasar por la API. | El launcher y el celular ven siempre la app en pantalla, las apps abiertas y el volumen. |

## 15. Plan de desarrollo

El plan empieza por lo que puede invalidar el proyecto (el control de Windows) y deja el pulido visual para después. Cada versión termina con un criterio que debe cumplirse antes de pasar a la siguiente.

| Versión | Contenido | Estado |
|---|---|---|
| v0.0 | Prueba técnica de ventanas, foco, teclas y volumen | Hecha, salvo tres comprobaciones manuales |
| v0.1 | Launcher en el televisor: kiosco, apps, atajo, volumen y configuración de Windows | En curso: código hecho; faltan las pruebas con el televisor |
| v0.2 | Control remoto: QR, PIN, token y WebSocket | Base creada |
| v0.3 | Reproductor y biblioteca: MPV + Jellyfin | Esqueleto |
| v1.0 | Sistema integrado: recuperación ante errores y pruebas de 4 h | Pendiente |

### Versión 0.0 — Prueba de concepto

- [x] Abrir Netflix y Crunchyroll en Edge con un perfil propio (`--user-data-dir`, `--app`).
- [x] Volver al launcher con un atajo global (Ctrl + Alt + H).
- [x] Mandar teclas a la ventana activa.
- [x] Ajustar el volumen del sistema con pycaw.
- [ ] Pulsar el atajo con el teclado físico, repetir con el televisor y medir la CPU (bloque 0 de la v0.1).

### Versión 0.1 — Launcher en el televisor

Objetivo: la laptop se comporta como un aparato. Enciende directo al launcher en el televisor, abre Netflix o Crunchyroll y vuelve al inicio sin mouse.

Estimación: **24 h de trabajo**, unas **3 semanas a 8 h por semana**. Inicio el 14 de diciembre de 2026; meta el 3 de enero de 2027.

| Bloque | Tareas | Tiempo | Semana | Terminado cuando… |
|---|---|---|---|---|
| 0. Cerrar la v0.0 | Atajo con el teclado físico (`--manual 60`); prueba 05 con el televisor como única pantalla; CPU con YouTube a 1080p (prueba 04). | 1,5 h | 1 (14–20 dic) | La tabla de `spikes/README.md` está completa y la prueba 05 da 24/24 con el televisor. |
| 1. Configuración de Windows | Checklist W1–W10; `scripts/check-windows.ps1`. | 3 h | 1 | `check-windows.ps1` no reporta fallos y tras reiniciar el launcher aparece en el televisor en menos de 60 s sin tocar nada. |
| 2. Launcher servido por FastAPI en kiosco | `start.ps1` y `stop.ps1` con el build y el perfil del launcher; proxy de Vite en desarrollo; el launcher se identifica por perfil. | 2 h | 1 | `start.ps1` en frío abre el launcher en kiosco; `stop.ps1` cierra todo sin dejar procesos ni el aviso "Restaurar páginas". |
| 3. Seguridad base | Validación de Origin en loopback y en `/ws/launcher`; formato de IDs; pruebas. | 2 h | 1 | Pruebas en verde: Origin ajeno → 403, `id` con `../` → 404, WebSocket con Origin ajeno → 1008. |
| 4. Aplicaciones y ventanas | `app_manager` sigue `hwnd`, reusa ventanas y cierra con WM_CLOSE; `window_service.focus()` en cascada; `POST /api/applications/{id}/close`. | 4 h | 2 (21–27 dic) | Abrir Netflix dos veces deja una sola ventana; cerrar desde el launcher no deja procesos; pruebas unitarias con un servicio de ventanas falso. |
| 5. Atajo y volumen | Ctrl + Alt + H en `hotkey_service`; `volume_service.py` con pycaw; `POST /api/system/volume` (sustituye a `/api/player/volume`); volumen en el estado; vol_up y vol_down al servicio de volumen, también con MPV activo. | 2,5 h | 2 | Desde Netflix, Ctrl + Alt + H muestra el launcher; + y − cambian el volumen en pasos de 2 y el launcher muestra el nivel. |
| 6. Navegación del launcher | Gestor de foco espacial; vistas Inicio, Aplicaciones y Configuración; zona segura; tarjetas desde el registro; Atrás nunca cierra el launcher. | 6 h | 3 (28 dic–3 ene) | Se recorre todo el launcher en el televisor solo con flechas, Enter y Esc; nada se recorta a 150 %; se lee a 3 m. |
| 7. Prueba de aceptación | Escenario de 1 h: arranque → Netflix → inicio → Crunchyroll → volumen → inicio, 10 ciclos; registrar resolución real de Netflix y Crunchyroll. | 1,5 h | 3 | 10 ciclos sin tocar el mouse ni la laptop y sin errores en `data/logs/backend.log`. |
| Margen | Imprevistos de DRM, foco o drivers. | 1,5 h | — | — |

Estado al 11 de diciembre de 2026:

| Bloque | Estado |
|---|---|
| 0. Cerrar la v0.0 | Pendiente (necesita el teclado físico y el televisor). |
| 1. Configuración de Windows | `check-windows.ps1` hecho; faltan los ajustes (W1, W10 y revisar W4, W7, W8). |
| 2. Launcher servido por FastAPI en kiosco | Hecho. `stop.ps1` cierra Edge con WM_CLOSE (`scripts/close_windows.py`). |
| 3. Seguridad base | Hecho, con pruebas (33 en total en el backend). |
| 4. Aplicaciones y ventanas | Hecho, con pruebas unitarias; la validación en el escritorio está pendiente (sección 13.1). |
| 5. Atajo y volumen | Hecho; volumen validado en el escritorio real. |
| 6. Navegación del launcher | Hecho: filas por tipo, apps abiertas, cerrar apps, indicador de volumen; falta probarlo en el televisor. |
| 7. Prueba de aceptación | `spikes/06_e2e_v01.py` lista; falta el escenario de 1 h con el televisor. |

Criterio de terminado de la v0.1 (todos):

- [ ] Al encender la laptop, el launcher aparece en el televisor sin intervención.
- [ ] Se abren Netflix y Crunchyroll desde el launcher con el perfil de streaming y la sesión iniciada.
- [ ] Ctrl + Alt + H devuelve al launcher desde cualquier app, siempre al primer intento.
- [ ] El volumen se ajusta desde el launcher y se ve el nivel actual.
- [ ] La laptop no se suspende ni muestra avisos durante 1 h; el audio sale por el televisor.
- [ ] `pytest` y `ruff` en verde; la API rechaza IDs no registrados y Origins ajenos.
- [ ] Este documento y `README.md` reflejan lo construido.

### Versión 0.2 — Control remoto

- [ ] Página del celular y canal WebSocket con reconexión.
- [ ] Vinculación por QR, PIN y token; tokens guardados como hash en `data/`.
- [ ] Unificar teclado, mando y celular en el Input Manager.
- [ ] Inyectar teclas en la ventana activa desde el celular.

Criterio para avanzar: el celular, vinculado con PIN, controla el launcher, Netflix y el volumen; un dispositivo sin token no puede enviar comandos.

### Versión 0.3 — Reproductor y biblioteca

- [ ] Instalar MPV y configurar IPC y decodificación por hardware.
- [ ] Crear el servicio de reproducción en Python.
- [ ] Instalar Jellyfin y apuntarlo a las carpetas de contenido.
- [ ] Mostrar la biblioteca de Jellyfin en el launcher y reproducir en MPV.
- [ ] Añadir caché de imágenes.

Criterio para avanzar: se elige una película local desde el celular y se controla su reproducción.

### Versión 1.0 — Sistema integrado

- [ ] Cierre ordenado de servicios.
- [ ] Recuperación ante errores: reiniciar el backend o el launcher si se caen.
- [ ] Optimizar el consumo de recursos.
- [ ] Pruebas de uso prolongado (sesiones de 4 horas) y documentación.

## 16. Riesgos técnicos

Los dos riesgos mayores (el retorno al launcher y el control de apps externas) quedaron validados en la v0.0.

| Riesgo | Impacto | Mitigación | Estado |
|---|---|---|---|
| El launcher no recupera el foco cuando Edge está en primer plano | Alto | Ctrl + Alt + H con RegisterHotKey; foco en cascada | Validado en la v0.0 |
| Las teclas enviadas no llegan a las apps de Edge | Alto | SendInput sobre la ventana activa; sin procesos elevados | Validado en la v0.0 |
| El PID de la app no sirve para seguirla | Medio | Seguir `hwnd` por perfil | Detectado en la v0.0; se resuelve en la v0.1 |
| Una página web usa la API desde 127.0.0.1 | Medio | Validar Origin en peticiones locales | Se resuelve en la v0.1 |
| Video entrecortado por AV1 sin decodificación por hardware | Medio | Desactivar AV1 en YouTube; hwdec=auto-safe en MPV | Se mide en la v0.1 (bloque 0) |
| Un servicio limita la resolución en el navegador | Medio | Usar Edge; documentar la resolución real | v0.1 (bloque 7) |
| Windows abre ventanas en la pantalla de la laptop | Medio | Modo "solo segunda pantalla" (W5) | v0.1 |
| El celular pierde la conexión | Bajo | Reconexión automática e indicador de estado | v0.2 |
| Un reinicio de Windows Update en plena reproducción | Bajo | Horas activas (W9) | v0.1 |
| Edge en modo kiosco no basta para gestionar ventanas | Medio | Envolver el launcher en Tauri | Vigilado; sin indicios en la v0.0 |

## 17. Requisitos y presupuesto

El prototipo completo se desarrolla sin compras adicionales; todo el software es gratuito y solo los servicios de streaming requieren suscripción.

Hardware

- Laptop con Windows 11 y salida HDMI.
- Televisor con entrada HDMI y cable compatible.
- Teléfono en la misma red Wi-Fi.
- Opcional: mando de Xbox o compatible, mini teclado inalámbrico o air mouse.

Software

- Node.js y npm para el launcher.
- Python 3.11 con entorno virtual: FastAPI, pywin32 y pycaw.
- Microsoft Edge para el launcher y los servicios web.
- MPV para la reproducción local (desde la v0.3).
- Jellyfin Server para la biblioteca (desde la v0.3).

| Elemento | Costo previsto |
|---|---|
| Laptop y televisor existentes | $0 adicionales |
| Herramientas de desarrollo y multimedia | $0 |
| Control desde el celular | $0 |
| Mando, mini teclado o air mouse (opcional) | Por cotizar |
| Servicios de streaming | Según suscripción |

## 18. Primeros pasos

El repositorio ya existe (`nexus-tv/`). En PowerShell, desde su raíz:

```
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements-dev.txt
cd frontend; npm install; npm run build; cd ..

# Prueba técnica de la v0.0 (≈1 min, roba el foco)
python spikes\05_windows_tech_test.py --manual 60
```

Después, `scripts\start.ps1` arranca el backend y abre el launcher en kiosco; `scripts\stop.ps1` lo cierra. MPV y Jellyfin no se instalan hasta la v0.3.

## 19. Criterios de éxito

El prototipo tiene éxito cuando se usa una noche completa desde el sofá sin tocar la laptop.

- [ ] El launcher se ve completo en el televisor, sin bordes recortados.
- [ ] Toda la navegación funciona sin mouse, con teclado, mando o celular.
- [ ] Las aplicaciones configuradas se abren desde la interfaz.
- [ ] Los servicios probados inician sesión y reproducen cuando el navegador y el DRM son compatibles.
- [ ] Desde cualquier aplicación se vuelve al launcher con un solo botón.
- [ ] El celular se vincula por QR y PIN, y solo dispositivos vinculados envían comandos.
- [ ] Un video de YouTube a 1080p se reproduce sin cortes.
- [ ] El sistema arranca solo al encender la laptop.
- [ ] Una sesión de 4 horas termina sin reinicios ni bloqueos.

## 20. Evolución futura

La separación entre launcher, backend y servicios permite mover el sistema a una mini PC sin reescribirlo; solo window_service, hotkey_service, input_manager y volume_service dependen de Windows.

- Migrar a una mini PC dedicada y dejar la laptop libre.
- Adaptador USB-CEC para usar el control original del televisor.
- Nuevas aplicaciones añadiendo entradas en config.json.
- Automatizaciones domésticas y asistente por voz como nuevos servicios del backend.
- Pausar la reproducción al volver al inicio mediante los controles multimedia de Windows (SMTC), en lugar de dejar el audio de la app en segundo plano.
- Modo puntero (touchpad) en el control remoto, para webs que no se manejan bien con flechas.
- Encender el televisor por HDMI-CEC con un adaptador USB-CEC.

Documento de diseño técnico · Versión 2.3

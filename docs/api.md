# API de NEXUS TV

Backend FastAPI en `http://<ip-de-la-laptop>:8000`. Sirve también el launcher (build de Vue) en `/` y el control remoto en `/remote/`. Documentación interactiva en `/docs` mientras corre el servidor.

Decisiones de diseño: [architecture.md](architecture.md), secciones 11, 12 y 14.

## Autenticación

- **Launcher (TV):** corre en la misma laptop y se conecta desde `127.0.0.1`. Una petición de loopback no necesita token solo si no trae cabecera `Origin` o si su `Origin` es el del launcher (`http://localhost:8000`, `http://127.0.0.1:8000` o Vite en desarrollo); con otro `Origin` → `403`. Así una página abierta en Edge no puede usar la API.
- **Celular:** valida el PIN en `POST /api/pairing` y recibe un token. Todas las demás rutas exigen `Authorization: Bearer <token>`.
- Las rutas marcadas como *solo local* responden `403` a cualquier cliente que no sea la propia laptop.

## REST

| Método | Ruta | Acceso | Propósito |
|---|---|---|---|
| GET | `/api/status` | token | Estado: app en pantalla, apps abiertas, volumen y reproductor |
| POST | `/api/pairing` | público | Validar el PIN `{pin, device_name}` y emitir un token |
| POST | `/api/pairing/start` | solo local | Generar PIN + QR para mostrar en el TV |
| GET | `/api/pairing/sessions` | solo local | Listar dispositivos vinculados |
| DELETE | `/api/pairing/sessions/{id}` | solo local | Revocar un dispositivo |
| GET | `/api/applications` | token | Listar aplicaciones habilitadas: `{id, name, type, color}`, sin URL |
| POST | `/api/applications/{id}/launch` | token | Abrir una aplicación registrada, o enfocar su ventana si ya está abierta |
| POST | `/api/applications/{id}/close` | token | Cerrar la ventana de una aplicación registrada (WM_CLOSE) |
| POST | `/api/system/home` | token | Volver al launcher (misma acción que Ctrl + Alt + H) |
| POST | `/api/system/volume` | token | Volumen del sistema: `{level}` (0–100), `{delta}` o `{muted}`. Cambiar el nivel quita el silencio. Devuelve `{level, muted, device}`; `503` si no hay dispositivo |
| POST | `/api/input` | token | Enviar una acción normalizada `{action}` |
| GET | `/api/media` | token | Consultar la biblioteca de Jellyfin (v0.3) |
| POST | `/api/player/play` | token | Reproducir `{media_id}` (v0.3) |
| POST | `/api/player/pause` | token | Pausar o reanudar |
| POST | `/api/player/stop` | token | Detener la reproducción |
| POST | `/api/player/seek` | token | `{seconds, relative}` |
| GET | `/api/settings` | token | Configuración visible (atajo, interfaz, vinculación) |

### Acciones normalizadas

`up`, `down`, `left`, `right`, `select`, `back`, `home`, `play_pause`, `vol_up`, `vol_down`.
Cualquier otro valor se rechaza con `422`. `vol_up` y `vol_down` van siempre al volumen del sistema (pasos de 2).

### Puntero y texto (apps web)

`POST /api/input` y el WebSocket aceptan, además de `{action}`, exactamente uno de estos campos:

| Mensaje | Efecto |
|---|---|
| `{"pointer": {"dx": 12, "dy": -4}}` | Mueve el puntero (cada valor entre −400 y 400); no sale de la ventana de la app |
| `{"click": "left"}` | Clic donde está el puntero, solo si está dentro de la app |
| `{"scroll": -2}` | Rueda del ratón (−10 a 10; negativo baja) |
| `{"text": "lofi"}` | Escribe texto imprimible (1–64 caracteres) sin modificadores |
| `{"key": "backspace"}` | Borra un carácter |

Solo funcionan con una app de NEXUS TV en primer plano; si no, responden `{"target": "ignored"}`. Lo escrito no se guarda en los registros.

### Entradas aceptadas

La API recibe solo IDs y valores de listas cerradas: IDs de aplicaciones registradas en `config.json` (`^[a-z0-9_-]{1,32}$`, otro → `404`), acciones normalizadas e IDs de Jellyfin. Nunca rutas de archivo, URLs, argumentos ni teclas arbitrarias.

## WebSocket

| Ruta | Cliente | Mensajes |
|---|---|---|
| `/ws/remote?token=…` | Celular | Envía `{"action": "up"}`; recibe `{"type": "status", …}`. Se valida el token y la cabecera `Origin`. Token inválido → cierre `1008`. |
| `/ws/launcher` | Launcher (solo local, con el `Origin` del launcher) | Recibe `{"type": "status", …}` y `{"type": "input", "action": "…"}` cuando el Input Manager dirige una acción al launcher. |

### Mensaje de estado

El backend lo envía al conectar y cada vez que cambia (lo vigila cada segundo, así que también refleja el atajo global, Alt + F4 o el volumen de Windows). `volume` es `null` si no hay dispositivo de audio.

```json
{
  "type": "status",
  "active_app": "netflix",
  "open_apps": ["netflix", "youtube"],
  "volume": { "level": 25, "muted": false, "device": "TV (HDMI)" },
  "player": { "active": false, "media_id": null }
}
```

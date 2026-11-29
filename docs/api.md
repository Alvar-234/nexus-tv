# API de NEXUS TV

Backend FastAPI en `http://<ip-de-la-laptop>:8000`. Documentación interactiva en `/docs` mientras corre el servidor.

## Autenticación

- **Launcher (TV):** corre en la misma laptop y se conecta desde `127.0.0.1`; las peticiones de loopback no necesitan token.
- **Celular:** valida el PIN en `POST /api/pairing` y recibe un token. Todas las demás rutas exigen `Authorization: Bearer <token>`.
- Las rutas marcadas como *solo local* responden `403` a cualquier cliente que no sea la propia laptop.

## REST

| Método | Ruta | Acceso | Propósito |
|---|---|---|---|
| GET | `/api/status` | token | Estado general, aplicación activa y reproductor |
| POST | `/api/pairing` | público | Validar el PIN `{pin, device_name}` y emitir un token |
| POST | `/api/pairing/start` | solo local | Generar PIN + QR para mostrar en el TV |
| GET | `/api/pairing/sessions` | solo local | Listar dispositivos vinculados |
| DELETE | `/api/pairing/sessions/{id}` | solo local | Revocar un dispositivo |
| GET | `/api/applications` | token | Listar aplicaciones habilitadas |
| POST | `/api/applications/{id}/launch` | token | Abrir una aplicación registrada |
| POST | `/api/system/home` | token | Volver al launcher (misma acción que el atajo global) |
| POST | `/api/input` | token | Enviar una acción normalizada `{action}` |
| GET | `/api/media` | token | Consultar la biblioteca de Jellyfin (v0.4) |
| POST | `/api/player/play` | token | Reproducir `{media_id}` (v0.4) |
| POST | `/api/player/pause` | token | Pausar o reanudar |
| POST | `/api/player/stop` | token | Detener la reproducción |
| POST | `/api/player/seek` | token | `{seconds, relative}` |
| POST | `/api/player/volume` | token | `{level}` (0–100) o `{delta}` |
| GET | `/api/settings` | token | Configuración visible (atajo, interfaz, vinculación) |

### Acciones normalizadas

`up`, `down`, `left`, `right`, `select`, `back`, `home`, `play_pause`, `vol_up`, `vol_down`.
Cualquier otro valor se rechaza con `422`.

## WebSocket

| Ruta | Cliente | Mensajes |
|---|---|---|
| `/ws/remote?token=…` | Celular | Envía `{"action": "up"}`; recibe `{"type": "status", …}`. Se valida el token y la cabecera `Origin`. Token inválido → cierre `1008`. |
| `/ws/launcher` | Launcher (solo local) | Recibe `{"type": "status", …}` y `{"type": "input", "action": "…"}` cuando el Input Manager dirige una acción al launcher. |

### Mensaje de estado

```json
{
  "type": "status",
  "active_app": "netflix",
  "player": { "active": false, "media_id": null }
}
```

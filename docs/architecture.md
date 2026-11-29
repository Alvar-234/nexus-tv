# NEXUS TV — Arquitectura y plan de desarrollo v2.1

Nov 29, 2026 · @Alvaro

## Cambios respecto a la versión 2.0

La versión 2.1 adelanta la validación de los riesgos de Windows (foco, ventanas y entrada) a una nueva v0.0, y delega la biblioteca multimedia a Jellyfin.

| Área | Cambio |
|---|---|
| Plan | Nueva v0.0: prueba de concepto de foco, retorno al launcher y envío de teclas antes de diseñar la interfaz. El control remoto pasa a la v0.3 y el reproductor se une a Jellyfin en la v0.4. |
| Control | Atajo global a nivel de sistema para volver al launcher desde cualquier aplicación. |
| Control | El Input Manager vive solo en el backend e inyecta teclas en la ventana activa. |
| Control remoto | Página web local en lugar de PWA instalable (la PWA exige HTTPS); vinculación por código QR. |
| Multimedia | Jellyfin pasa a ser la única biblioteca; se elimina el escáner propio. |
| Persistencia | Un solo archivo de configuración; SQLite solo si surge la necesidad. |
| Hardware | Nueva sección de configuración de Windows y decodificación por hardware. |
| Interfaz | Nueva sección de diseño para ver a distancia. |
| Seguridad | Tokens de sesión, validación de Origin, IDs en lugar de rutas y firewall por perfil privado. |
| Riesgos | Nueva sección con los riesgos técnicos y su mitigación. |

## 1. Descripción general

NEXUS TV convierte un televisor convencional con entrada HDMI en un centro de entretenimiento controlado desde una laptop con Windows 11. Ofrece una interfaz propia para ver a distancia, acceso a servicios de streaming, reproducción local y control desde teclado, mando o teléfono.

La solución es híbrida. Desarrolla sus propios módulos de interfaz, navegación, administración de aplicaciones y control, y se apoya en herramientas existentes (Edge, MPV y Jellyfin) para la reproducción y la biblioteca.

Propuesta de valor. Kodi o Jellyfin Media Player ya cubren buena parte de un centro multimedia. El valor de NEXUS TV está en tres piezas propias: un launcher unificado para servicios web y contenido local, un control remoto desde el celular que funciona también dentro de aplicaciones externas, y el aprendizaje que deja construirlo.

| Elemento | Valor |
|---|---|
| Equipo principal | Laptop Dell Inspiron 15 3525 con Windows 11, conectada por HDMI |
| Pantalla objetivo | Televisor convencional de 32 a 40 pulgadas |
| Enfoque | Software propio + aplicaciones web + multimedia local |

## 2. Objetivos

Objetivo general. Diseñar e implementar un entorno multimedia modular que se ejecute en una laptop con Windows 11 y se vea en un televisor por HDMI, con acceso centralizado a servicios web, contenido local y controles físicos y remotos.

Objetivos específicos

- Validar primero que Windows permite controlar el foco, volver al launcher y enviar teclas a aplicaciones externas.
- Construir un launcher propio optimizado para televisión y navegación sin mouse.
- Integrar aplicaciones y servicios web mediante un administrador configurable.
- Incorporar un reproductor local (MPV) controlado desde el backend.
- Desarrollar un control remoto web para teléfonos en la misma red local, que funcione también dentro de aplicaciones externas.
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

Los tres clientes nunca controlan Edge ni MPV directamente; así, cambiar de Windows a otro sistema solo afecta a los servicios de ventanas, atajo y entrada.

| Capa | Tecnología | Responsabilidad |
|---|---|---|
| Presentación | Vue 3 + TypeScript | Launcher, vistas, tarjetas, foco y configuración. |
| Control remoto | Página web ligera | Botones del celular y estado en tiempo real. |
| Servicios | FastAPI (REST + WebSocket) | Estado, aplicaciones, entrada, reproductor y biblioteca. |
| Sistema | Win32 (pywin32) | Ventanas, foco, atajo global e inyección de teclas. |
| Multimedia | MPV + Jellyfin | Reproducción local y biblioteca con metadatos. |
| Persistencia | config/config.json | Aplicaciones y preferencias. SQLite solo si hace falta historial o favoritos. |

### 4.1 Flujo general

- El usuario pulsa un botón en el teclado, el mando o el celular.
- El cliente envía una acción normalizada al backend por HTTP o WebSocket.
- El Input Manager decide el destino según qué está en primer plano: el launcher, MPV o la aplicación externa.
- El servicio correspondiente ejecuta la acción: abre una aplicación, inyecta una tecla, controla MPV o consulta Jellyfin.
- El backend difunde el nuevo estado por WebSocket al launcher y al celular.

## 5. Integración de plataformas

Los servicios comerciales se abren en Microsoft Edge, que en Windows suele ofrecer el soporte de DRM más completo; Jellyfin y MPV se integran directamente.

| Servicio | Integración | Modalidad |
|---|---|---|
| YouTube | Sitio web; API oficial opcional para metadatos. | Edge en modo aplicación. Desactivar AV1 en la configuración de reproducción de YouTube. |
| Netflix | Sitio oficial con sesión del usuario. | Edge; validar DRM y resolución. |
| Crunchyroll | Sitio oficial con sesión del usuario. | Edge; validar compatibilidad. |
| Prime Video | Sitio oficial. | Edge; validar DRM y resolución. |
| Disney+ | Sitio oficial. | Edge; validar DRM y resolución. |
| Jellyfin | API REST y biblioteca. | Integración propia; los streams se reproducen en MPV. |
| MPV | Interfaz IPC local (named pipe en Windows). | Integración propia con decodificación por hardware. |

No se garantiza que todos los servicios reproduzcan en cualquier navegador o resolución: depende de su DRM, navegador, sistema, códecs, región y suscripción. El proyecto no intentará eludir protecciones ni extraer streams protegidos. La resolución real de cada servicio se registra durante la v0.2.

## 6. Administrador de aplicaciones

El Application Manager solo lanza aplicaciones que estén en su registro; el cliente envía un identificador, nunca una URL ni un comando.

Cada entrada define identificador, nombre, tipo, URL, navegador, modo de apertura e icono. Los procesos se inician con subprocess y una lista de argumentos, sin shell=True. Edge se abre con un perfil dedicado (--user-data-dir) para que las sesiones de streaming no se mezclen con el navegador personal.

```
{
  "applications": [
    {
      "id": "youtube",
      "name": "YouTube",
      "type": "web",
      "url": "https://www.youtube.com",
      "browser": "edge",
      "mode": "app",
      "icon": "icons/youtube.png",
      "enabled": true
    },
    {
      "id": "netflix",
      "name": "Netflix",
      "type": "streaming",
      "url": "https://www.netflix.com",
      "browser": "edge",
      "mode": "kiosk",
      "icon": "icons/netflix.png",
      "enabled": true
    }
  ]
}
```

| Modo | Comando de Edge | Uso |
|---|---|---|
| app | msedge --app=<url> | Ventana sin barra de direcciones. |
| kiosk | msedge --kiosk <url> --edge-kiosk-type=fullscreen | Pantalla completa sin controles del navegador. |
| external | msedge <url> | Ventana normal, para depuración. |

Al lanzar una aplicación, el manager guarda el identificador del proceso para poder devolver el foco al launcher o cerrarla con el atajo global.

## 7. Sistema de control

Todas las entradas llegan a un solo Input Manager en el backend, que decide si la acción va al launcher, a MPV o a la ventana activa.

### 7.1 Input Manager

- Vive solo en el backend (backend/app/services/input_manager.py). El frontend solo traduce teclas locales a eventos y los envía.
- Normaliza teclado, mando y celular en un conjunto fijo de acciones: up, down, left, right, select, back, home, play_pause, vol_up, vol_down.
- Cuando una aplicación externa tiene el foco, inyecta la tecla equivalente con SendInput de Win32 (por ejemplo, con pywin32 o ctypes).
- Windows no permite inyectar teclas en ventanas que se ejecutan como administrador; ninguna aplicación se lanza elevada.

### 7.2 Atajo global para volver al inicio

Cuando Edge está en primer plano, el launcher no recibe teclas. Por eso el backend registra un atajo global con RegisterHotKey de Win32 (o con AutoHotkey como alternativa). Al pulsarlo, el backend minimiza o cierra la aplicación activa y devuelve el foco al launcher.

Se usa una combinación dedicada (por ejemplo, Ctrl + Alt + Inicio) en lugar de la tecla Inicio sola, para no romper su uso dentro de las aplicaciones. El botón Inicio del celular dispara la misma acción.

### 7.3 Control físico

| Entrada | Acción |
|---|---|
| Flechas / cruceta del mando | Mover la selección |
| Enter / botón A | Seleccionar o confirmar |
| Esc / botón B | Regresar |
| Atajo global / botones View + Menu del mando | Volver al inicio desde cualquier aplicación |
| Espacio | Pausar o reproducir |
| + / − | Ajustar volumen según el contexto |

Un mando de Xbox o compatible funciona sin costo mediante la Gamepad API del navegador dentro del launcher. Fuera del launcher, el backend lo lee con una biblioteca de Python como inputs o pygame. Más adelante se puede añadir un mini teclado inalámbrico o un air mouse HID.

### 7.4 Control desde el celular

Es una página web adaptable que el teléfono abre en la misma red Wi-Fi; no se instala como PWA, porque los service workers exigen HTTPS y la red local usa http://. Si más adelante se quiere instalar, se puede generar un certificado local con una herramienta como mkcert.

- El televisor muestra un código QR con la URL y un PIN de 6 dígitos.
- Tras validar el PIN, el backend emite un token de sesión que el teléfono guarda.
- Botones direccionales, seleccionar, atrás, inicio, reproducción y volumen.
- Indicador de conexión, aplicación activa y estado del reproductor.
- Reconexión automática del WebSocket si se pierde la red.

## 8. Configuración de Windows y hardware

La laptop debe comportarse como un aparato: encender directo al launcher, no suspenderse durante una película y sacar audio por el televisor.

| Ajuste | Valor recomendado | Motivo |
|---|---|---|
| Al cerrar la tapa (conectada) | No hacer nada | Usar la laptop cerrada junto al televisor. |
| Suspensión y apagado de pantalla (conectada) | Nunca | Evitar cortes durante la reproducción. |
| Salida de audio | Televisor (HDMI) | Windows no siempre cambia la salida solo. |
| Modo de pantalla | Solo segunda pantalla, 1920 × 1080 | Evitar que ventanas se abran en la pantalla de la laptop. |
| Escalado | 150 % como punto de partida | Ajustar según la distancia al televisor. |
| Overscan | Modo "Just Scan", "Ajustar a pantalla" o 1:1 en el televisor | Evitar que se recorten los bordes. |
| Inicio automático | Tarea del Programador de tareas al iniciar sesión | Arrancar backend y launcher sin intervención. |
| Notificaciones | Modo No molestar | Evitar avisos sobre la película. |
| Windows Update | Horas activas en el horario de uso | Evitar reinicios en plena reproducción. |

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
smart-tv-diy/
├── frontend/                 # Launcher (Vue 3 + TypeScript)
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
│   └── install-autostart.ps1
├── spikes/                   # Pruebas de concepto de la v0.0
├── docs/
│   ├── architecture.md
│   └── api.md
└── README.md
```

Frente a la versión 2.0 se eliminan adapters/ y database/, que no tenían una función distinta de los servicios. Los scripts pasan a PowerShell para manejar procesos con más control.

## 11. API

Todas las rutas, salvo /api/pairing, exigen el token de sesión en la cabecera Authorization; los medios y las aplicaciones se identifican por ID, nunca por ruta o URL.

| Método | Ruta | Propósito |
|---|---|---|
| GET | /api/status | Estado general, aplicación activa y reproductor. |
| POST | /api/pairing | Validar el PIN y emitir un token de sesión. |
| GET | /api/applications | Listar aplicaciones habilitadas. |
| POST | /api/applications/{id}/launch | Abrir una aplicación registrada. |
| POST | /api/system/home | Volver al launcher (misma acción que el atajo global). |
| POST | /api/input | Enviar una acción normalizada (up, select, back…). |
| GET | /api/media | Consultar la biblioteca de Jellyfin. |
| POST | /api/player/play | Reproducir un medio por su media_id. |
| POST | /api/player/pause | Pausar o reanudar. |
| POST | /api/player/stop | Detener la reproducción. |
| POST | /api/player/seek | Cambiar la posición. |
| POST | /api/player/volume | Ajustar el volumen. |
| GET | /api/settings | Consultar la configuración. |
| WS | /ws/remote?token=… | Canal en tiempo real con el celular. |

## 12. Seguridad y privacidad

El backend puede abrir programas y enviar teclas, así que se trata como un servicio sensible aunque solo esté en la red local.

- Red: FastAPI escucha en la IP local de la laptop y una regla del Firewall de Windows limita el puerto al perfil de red privada. Ningún puerto se publica en el router.
- Vinculación: el PIN de 6 dígitos cambia en cada sesión de emparejamiento y caduca a los 2 minutos; tras 5 intentos fallidos se bloquea temporalmente.
- Sesiones: tras el PIN se emite un token aleatorio que el usuario puede revocar desde Configuración.
- WebSocket: se valida el token y la cabecera Origin en cada conexión.
- Lista blanca: solo se aceptan acciones normalizadas, IDs de aplicaciones registradas e IDs de medios. Nunca rutas de archivo, URLs ni comandos enviados por el cliente.
- Procesos: subprocess con lista de argumentos y sin shell=True; nada se ejecuta como administrador.
- Credenciales: las contraseñas de streaming no se guardan en el proyecto; cada plataforma gestiona su sesión en el perfil dedicado de Edge. La clave de API de Jellyfin vive en una variable de entorno, fuera del repositorio.
- Registro: los comandos remotos se anotan en data/logs con hora y dispositivo.

## 13. Plan de desarrollo

El plan empieza por lo que puede invalidar el proyecto (el control de Windows) y deja el pulido visual para después. Cada versión termina con un criterio que debe cumplirse antes de pasar a la siguiente.

### Versión 0.0 — Prueba de concepto (un fin de semana)

- [ ] Abrir Netflix en Edge en modo kiosco desde un script de Python.
- [ ] Registrar un atajo global y, al pulsarlo, devolver el foco a otra ventana.
- [ ] Enviar una tecla desde el celular, por HTTP, y que Netflix la reciba (pausar con Espacio).
- [ ] Medir el uso de CPU con un video de YouTube a 1080p.

Criterio para avanzar: las tres primeras pruebas funcionan. Si falla alguna, se evalúa AutoHotkey o Tauri antes de seguir.

### Versión 0.1 — Launcher

- [ ] Inicializar Vue 3 + TypeScript con Vite.
- [ ] Diseñar la pantalla principal a 1920 × 1080 dentro de la zona segura.
- [ ] Implementar el gestor de foco espacial y los estados de selección.
- [ ] Preparar las vistas de inicio, aplicaciones y configuración.
- [ ] Añadir registro de errores desde el inicio.

Criterio para avanzar: se navega todo el launcher en el televisor sin mouse.

### Versión 0.2 — Aplicaciones y ventanas

- [ ] Crear el registro configurable de aplicaciones.
- [ ] Lanzar Edge con perfil dedicado en modo aplicación o kiosco.
- [ ] Convertir el atajo global de la v0.0 en hotkey_service.py.
- [ ] Probar YouTube, Netflix y Crunchyroll: sesión, DRM y resolución real.

Criterio para avanzar: se abre cualquier aplicación y se vuelve al launcher sin tocar la laptop.

### Versión 0.3 — Control remoto

- [ ] Crear la página del celular y el canal WebSocket.
- [ ] Implementar vinculación por QR, PIN y token.
- [ ] Unificar teclado, mando y celular en el Input Manager.
- [ ] Inyectar teclas en la ventana activa.

Criterio para avanzar: el celular controla el launcher y Netflix.

### Versión 0.4 — Reproductor y biblioteca

- [ ] Instalar MPV y configurar IPC y decodificación por hardware.
- [ ] Crear el servicio de reproducción en Python.
- [ ] Instalar Jellyfin y apuntarlo a las carpetas de contenido.
- [ ] Mostrar la biblioteca de Jellyfin en el launcher y reproducir en MPV.
- [ ] Añadir caché de imágenes.

Criterio para avanzar: se elige una película local desde el celular y se controla su reproducción.

### Versión 1.0 — Sistema integrado

- [ ] Inicio automático y cierre ordenado de servicios.
- [ ] Pantalla completa y selección de monitor.
- [ ] Recuperación ante errores: reiniciar el backend o el launcher si se caen.
- [ ] Optimizar el consumo de recursos.
- [ ] Pruebas de uso prolongado (sesiones de 4 horas) y documentación.

El control remoto pasa antes que el reproductor porque es lo que hace usable el sistema desde el sofá; MPV y Jellyfin se integran juntos porque comparten el flujo de reproducción.

## 14. Riesgos técnicos

Los dos riesgos mayores (el retorno al launcher y el control de apps externas) se validan en la v0.0, antes de invertir en la interfaz.

| Riesgo | Impacto | Mitigación | Se valida en |
|---|---|---|---|
| El launcher no recupera el foco cuando Edge está en pantalla completa | Alto | Atajo global con RegisterHotKey; alternativa con AutoHotkey | v0.0 |
| Las teclas enviadas desde el celular no llegan a Netflix o YouTube | Alto | SendInput sobre la ventana activa; sin procesos elevados | v0.0 |
| Video entrecortado por AV1 sin decodificación por hardware | Medio | Desactivar AV1 en YouTube; hwdec=auto-safe en MPV | v0.0 |
| Un servicio limita la resolución en el navegador | Medio | Usar Edge; documentar la resolución real de cada servicio | v0.2 |
| Windows abre ventanas en la pantalla de la laptop | Medio | Modo "solo segunda pantalla"; posicionar ventanas desde window_service | v0.2 |
| El celular pierde la conexión | Bajo | Reconexión automática e indicador de estado | v0.3 |
| Un reinicio de Windows Update en plena reproducción | Bajo | Horas activas configuradas | v1.0 |
| Edge en modo kiosco no basta para gestionar ventanas | Medio | Envolver el launcher en Tauri | v1.0 |

## 15. Requisitos y presupuesto

El prototipo completo se desarrolla sin compras adicionales; todo el software es gratuito y solo los servicios de streaming requieren suscripción.

Hardware

- Laptop con Windows 11 y salida HDMI.
- Televisor con entrada HDMI y cable compatible.
- Teléfono en la misma red Wi-Fi.
- Opcional: mando de Xbox o compatible, mini teclado inalámbrico o air mouse.

Software

- Node.js y npm para el launcher y el control remoto.
- Python 3 con entorno virtual para FastAPI y pywin32.
- Microsoft Edge para los servicios web.
- MPV para la reproducción local (desde la v0.4).
- Jellyfin Server para la biblioteca (desde la v0.4).
| Elemento | Costo previsto |
|---|---|
| Laptop y televisor existentes | $0 adicionales |
| Herramientas de desarrollo y multimedia | $0 |
| Control desde el celular | $0 |
| Mando, mini teclado o air mouse (opcional) | Por cotizar |
| Servicios de streaming | Según suscripción |

## 16. Primeros pasos

El desarrollo empieza por la v0.0 en spikes/, con Python; el launcher en Vue llega después. En PowerShell:

```
mkdir smart-tv-diy
cd smart-tv-diy
mkdir spikes

python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install fastapi uvicorn pywin32
```

Primera prueba: abrir Netflix en modo kiosco desde Python.

```
import subprocess

EDGE = r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe"

subprocess.Popen([
    EDGE,
    "--kiosk", "https://www.netflix.com",
    "--edge-kiosk-type=fullscreen",
    r"--user-data-dir=C:\nexus-tv\edge-profile",
])
```

Las siguientes pruebas de la v0.0 añaden el atajo global y un endpoint POST /key que inyecta Espacio. Cuando las tres funcionen, se inicia el launcher:

```
npm create vite@latest frontend -- --template vue-ts
cd frontend
npm install
npm install vue-router pinia lucide-vue-next
```

MPV y Jellyfin no se instalan hasta la v0.4.

## 17. Criterios de éxito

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

## 18. Evolución futura

La separación entre launcher, backend y servicios permite mover el sistema a una mini PC sin reescribirlo; solo window_service, hotkey_service e input_manager dependen de Windows.

- Migrar a una mini PC dedicada y dejar la laptop libre.
- Adaptador USB-CEC para usar el control original del televisor.
- Nuevas aplicaciones añadiendo entradas en config.json.
- Automatizaciones domésticas y asistente por voz como nuevos servicios del backend.

Documento de diseño técnico · Versión 2.1

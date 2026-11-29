// Control remoto de NEXUS TV: página web servida por el backend en /remote/.
// No es una PWA (los service workers exigen HTTPS y la red local usa http://).

const TOKEN_KEY = "nexus-token";
const $ = (id) => document.getElementById(id);

let ws = null;
let retry = 0;

function token() {
  return localStorage.getItem(TOKEN_KEY);
}

function show(view) {
  $("pair").hidden = view !== "pair";
  $("remote").hidden = view !== "remote";
}

function setConn(online) {
  const el = $("conn");
  el.textContent = online ? "Conectado" : "Desconectado";
  el.className = `conn ${online ? "on" : "off"}`;
}

async function pair(event) {
  event.preventDefault();
  $("pair-error").textContent = "";
  const res = await fetch("/api/pairing", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ pin: $("pin").value, device_name: deviceName() }),
  });
  if (!res.ok) {
    const { detail } = await res.json().catch(() => ({}));
    $("pair-error").textContent = detail || "No se pudo vincular";
    return;
  }
  const { token } = await res.json();
  localStorage.setItem(TOKEN_KEY, token);
  start();
}

function deviceName() {
  const ua = navigator.userAgent;
  if (/iPhone/.test(ua)) return "iPhone";
  if (/Android/.test(ua)) return "Android";
  return "celular";
}

function connect() {
  const proto = location.protocol === "https:" ? "wss" : "ws";
  ws = new WebSocket(`${proto}://${location.host}/ws/remote?token=${encodeURIComponent(token())}`);

  ws.onopen = () => {
    retry = 0;
    setConn(true);
  };

  ws.onmessage = (e) => {
    const msg = JSON.parse(e.data);
    if (msg.type === "status") {
      $("active-app").textContent = msg.active_app || (msg.player?.active ? "Reproductor" : "Launcher");
    }
  };

  ws.onclose = (e) => {
    setConn(false);
    if (e.code === 1008) {
      // Token inválido o revocado: volver a vincular.
      localStorage.removeItem(TOKEN_KEY);
      show("pair");
      return;
    }
    // Reconexión automática con espera creciente (máx. 10 s).
    retry = Math.min(retry + 1, 10);
    setTimeout(connect, retry * 1000);
  };
}

function send(action) {
  if (ws?.readyState === WebSocket.OPEN) {
    ws.send(JSON.stringify({ action }));
    navigator.vibrate?.(15);
  }
}

function start() {
  if (!token()) {
    show("pair");
    return;
  }
  show("remote");
  connect();
}

document.querySelectorAll("[data-action]").forEach((btn) => {
  btn.addEventListener("click", () => send(btn.dataset.action));
});
$("pair-form").addEventListener("submit", pair);
$("unpair").addEventListener("click", () => {
  localStorage.removeItem(TOKEN_KEY);
  ws?.close();
  show("pair");
});

start();

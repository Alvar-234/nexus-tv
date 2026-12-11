<script setup lang="ts">
import { nextTick, onBeforeUnmount, onMounted, ref } from 'vue'
import { focusFirst } from '../modules/navigation/focusManager'
import { api, type PairedSession, type PairingInfo } from '../services/api'
import { useSystemStore } from '../stores/system'

const system = useSystemStore()

const pairing = ref<PairingInfo | null>(null)
const remaining = ref(0)
const sessions = ref<PairedSession[]>([])
const error = ref<string | null>(null)
let timer: ReturnType<typeof setInterval> | undefined

async function loadSessions() {
  try {
    sessions.value = await api.sessions()
  } catch {
    error.value = 'No se pudo conectar con el backend'
  }
}

async function startPairing() {
  try {
    pairing.value = await api.startPairing()
    remaining.value = pairing.value.expires_in
    clearInterval(timer)
    timer = setInterval(() => {
      remaining.value -= 1
      if (remaining.value <= 0) {
        clearInterval(timer)
        pairing.value = null
        loadSessions()
      }
    }, 1000)
  } catch {
    error.value = 'No se pudo generar el PIN'
  }
}

async function revoke(id: string) {
  await api.revokeSession(id)
  await loadSessions()
}

onMounted(async () => {
  await loadSessions()
  nextTick(() => focusFirst('settings'))
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <section class="settings">
    <h1>Configuración</h1>
    <p v-if="error" class="error">{{ error }}</p>

    <div class="cols">
      <div>
        <h2>Vincular celular</h2>
        <div class="row" data-row="settings">
          <button class="action" data-focusable @click="startPairing">Mostrar código QR y PIN</button>
        </div>
        <div v-if="pairing" class="pairing">
          <div class="qr" v-html="pairing.qr_svg" />
          <div>
            <p class="muted">Escanea el código o abre</p>
            <p class="url">{{ pairing.url }}</p>
            <p class="muted">PIN</p>
            <p class="pin">{{ pairing.pin }}</p>
            <p class="muted">Caduca en {{ remaining }} s</p>
          </div>
        </div>
      </div>

      <div>
        <h2>Dispositivos vinculados</h2>
        <p v-if="!sessions.length" class="muted">Ninguno todavía.</p>
        <div class="list" data-row="sessions">
          <button v-for="s in sessions" :key="s.id" class="action" data-focusable @click="revoke(s.id)">
            {{ s.device_name }} · Revocar
          </button>
        </div>
      </div>
    </div>

    <h2 class="info-title">Control</h2>
    <ul class="info">
      <li>Volver al inicio desde cualquier app: <strong>Ctrl + Alt + H</strong>, View + Menu en el mando o Inicio en el celular.</li>
      <li>Volumen: <strong>+</strong> y <strong>−</strong> en el teclado o el celular.</li>
      <li v-if="system.status?.volume">Salida de audio: <strong>{{ system.status.volume.device }}</strong></li>
      <li>En Android, instala la app NEXUS TV y vincúlala con el mismo código QR.</li>
    </ul>
  </section>
</template>

<style scoped>
.cols { display: grid; grid-template-columns: 1fr 1fr; gap: 64px; }
.action { padding: 16px 28px; border-radius: 16px; background: var(--surface); }
.list { display: flex; flex-direction: column; align-items: flex-start; gap: 16px; padding: 8px; }
.pairing { display: flex; gap: 40px; align-items: center; margin-top: 16px; }
.qr { width: 280px; height: 280px; background: #fff; padding: 16px; border-radius: 16px; }
.qr :deep(svg) { width: 100%; height: 100%; }
.url { font-size: 28px; margin-bottom: 16px; }
.info-title { margin-top: 48px; }
.info { margin: 0; padding-left: 32px; display: grid; gap: 8px; color: var(--muted); }
.info strong { color: var(--text); }
.pin { font-size: 72px; font-weight: 700; letter-spacing: 12px; }
</style>

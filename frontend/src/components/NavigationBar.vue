<script setup lang="ts">
import { Clapperboard, House, LayoutGrid, Settings, Volume2, VolumeX } from 'lucide-vue-next'
import { onBeforeUnmount, onMounted, ref } from 'vue'

import type { Volume } from '../services/api'

defineProps<{ online: boolean; volume: Volume | null }>()

const links = [
  { to: '/', label: 'Inicio', icon: House },
  { to: '/apps', label: 'Aplicaciones', icon: LayoutGrid },
  { to: '/library', label: 'Biblioteca', icon: Clapperboard },
  { to: '/settings', label: 'Configuración', icon: Settings },
]

const clock = ref('')
let timer: ReturnType<typeof setInterval> | undefined
const tick = () => {
  clock.value = new Date().toLocaleTimeString('es', { hour: '2-digit', minute: '2-digit' })
}

onMounted(() => {
  tick()
  timer = setInterval(tick, 10_000)
})
onBeforeUnmount(() => clearInterval(timer))
</script>

<template>
  <header class="bar">
    <strong class="brand">NEXUS TV</strong>
    <nav data-row="nav">
      <RouterLink v-for="link in links" :key="link.to" :to="link.to" class="link" data-focusable>
        <component :is="link.icon" :size="28" />
        {{ link.label }}
      </RouterLink>
    </nav>
    <div class="meta">
      <span v-if="volume" class="vol">
        <component :is="volume.muted ? VolumeX : Volume2" :size="28" />
        {{ volume.muted ? '' : volume.level }}
      </span>
      <span class="dot" :class="{ on: online }" :title="online ? 'Backend conectado' : 'Backend desconectado'" />
      <span>{{ clock }}</span>
    </div>
  </header>
</template>

<style scoped>
.bar {
  display: flex;
  align-items: center;
  gap: 48px;
}
.brand { font-size: 32px; letter-spacing: 2px; }
nav { display: flex; gap: 16px; flex: 1; }
.link {
  display: inline-flex;
  align-items: center;
  gap: 12px;
  padding: 12px 24px;
  border-radius: 999px;
  color: var(--muted);
  text-decoration: none;
}
.link.router-link-exact-active { color: var(--text); background: var(--surface); }
.meta { display: flex; align-items: center; gap: 16px; font-size: 28px; }

.vol { display: inline-flex; align-items: center; gap: 8px; color: var(--muted); }
.dot { width: 14px; height: 14px; border-radius: 50%; background: var(--error); }
.dot.on { background: #3ccf91; }
</style>

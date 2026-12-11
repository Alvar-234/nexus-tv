<script setup lang="ts">
import { onBeforeUnmount, onMounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import NavigationBar from './components/NavigationBar.vue'
import VolumeOsd from './components/VolumeOsd.vue'
import { listenGamepad } from './modules/gamepad/gamepad'
import { activate, move } from './modules/navigation/focusManager'
import { listenKeyboard } from './modules/navigation/keyboard'
import { api, type Action } from './services/api'
import { connectLauncherSocket } from './services/websocket'
import { useSystemStore } from './stores/system'

const system = useSystemStore()
const router = useRouter()
const route = useRoute()

// Teclado, mando y celular terminan en la misma función.
function handleAction(action: Action) {
  switch (action) {
    case 'up':
    case 'down':
    case 'left':
    case 'right':
      move(action)
      break
    case 'select':
      activate()
      break
    case 'back':
      // Atrás regresa un nivel; en la pantalla de inicio no cierra el launcher.
      if (route.name !== 'home') router.push({ name: 'home' })
      break
    case 'home':
      router.push({ name: 'home' })
      break
    case 'vol_up':
    case 'vol_down':
      // El volumen es el del sistema: lo ajusta el backend (decisión D5).
      api.input(action).catch((e) => console.error(e))
      break
    default:
      break // play_pause no hace nada en el launcher
  }
}

const cleanups: Array<() => void> = []

onMounted(() => {
  cleanups.push(
    listenKeyboard(handleAction),
    listenGamepad(handleAction),
    connectLauncherSocket({
      onStatus: (s) => (system.status = s),
      onInput: handleAction,
      onConnection: (online) => (system.online = online),
    }),
  )
  system.loadApplications()
})

onBeforeUnmount(() => cleanups.forEach((fn) => fn()))
</script>

<template>
  <div class="safe-area">
    <NavigationBar :online="system.online" :volume="system.status?.volume ?? null" />
    <main class="content">
      <RouterView />
    </main>
    <VolumeOsd :volume="system.status?.volume ?? null" />
  </div>
</template>

<style scoped>
.safe-area {
  height: 100%;
  padding: var(--safe-y) var(--safe-x);
  display: flex;
  flex-direction: column;
  gap: 32px;
}
.content {
  flex: 1;
  min-height: 0;
  overflow: hidden;
}
</style>

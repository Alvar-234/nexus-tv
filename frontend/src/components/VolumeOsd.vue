<script setup lang="ts">
// Indicador de volumen en pantalla, como en un televisor: aparece 2 s cuando
// cambia el volumen (desde el teclado, el mando, el celular o Windows).
import { Volume2, VolumeX } from 'lucide-vue-next'
import { onBeforeUnmount, ref, watch } from 'vue'
import type { Volume } from '../services/api'

const props = defineProps<{ volume: Volume | null }>()
const visible = ref(false)
let timer: ReturnType<typeof setTimeout> | undefined
let first = true

watch(
  () => [props.volume?.level, props.volume?.muted],
  () => {
    if (first) {
      first = false // no mostrarlo al arrancar
      return
    }
    visible.value = true
    clearTimeout(timer)
    timer = setTimeout(() => (visible.value = false), 2000)
  },
)
onBeforeUnmount(() => clearTimeout(timer))
</script>

<template>
  <Transition name="osd">
    <div v-if="visible && volume" class="osd" role="status">
      <component :is="volume.muted ? VolumeX : Volume2" :size="40" />
      <div class="track"><div class="fill" :style="{ transform: `scaleX(${volume.muted ? 0 : volume.level / 100})` }" /></div>
      <span class="level">{{ volume.muted ? 'Silencio' : volume.level }}</span>
    </div>
  </Transition>
</template>

<style scoped>
.osd {
  position: fixed;
  left: 50%;
  bottom: calc(var(--safe-y) + 24px);
  translate: -50% 0;
  display: flex;
  align-items: center;
  gap: 24px;
  padding: 20px 32px;
  border-radius: 24px;
  background: rgba(23, 27, 36, 0.92);
  box-shadow: 0 12px 40px rgba(0, 0, 0, 0.6);
  z-index: 10;
}
.track { width: 480px; height: 12px; border-radius: 6px; background: var(--surface-2); overflow: hidden; }
.fill { height: 100%; background: var(--accent); transform-origin: left; transition: transform 150ms ease-out; }
.level { min-width: 120px; font-size: 32px; font-weight: 600; text-align: right; }
.osd-enter-active, .osd-leave-active { transition: opacity 150ms ease-out; }
.osd-enter-from, .osd-leave-to { opacity: 0; }
</style>

<script setup lang="ts">
import { computed } from 'vue'
import type { Application } from '../services/api'

const props = defineProps<{ app: Application; open?: boolean; loading?: boolean }>()
defineEmits<{ open: [id: string] }>()

// Color del servicio (config.json) o uno estable derivado del ID.
const background = computed(() => {
  if (props.app.color) return `linear-gradient(135deg, ${props.app.color}, color-mix(in srgb, ${props.app.color} 45%, #000))`
  const hue = [...props.app.id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7)
  return `linear-gradient(135deg, hsl(${hue} 70% 38%), hsl(${hue + 40} 70% 22%))`
})
</script>

<template>
  <button class="card" data-focusable :style="{ background }" :aria-busy="loading" @click="$emit('open', app.id)">
    <span v-if="open" class="badge">Abierta</span>
    <span v-if="loading" class="badge">Abriendo…</span>
    <span class="name">{{ app.name }}</span>
  </button>
</template>

<style scoped>
.card {
  position: relative;
  flex: 0 0 auto;
  width: 320px;
  height: 180px;
  border-radius: 20px;
  display: flex;
  align-items: flex-end;
  padding: 20px 24px;
  text-align: left;
}
.name { font-size: 34px; font-weight: 700; text-shadow: 0 2px 8px rgba(0, 0, 0, 0.4); }
.badge {
  position: absolute;
  top: 16px;
  left: 20px;
  font-size: var(--fs-small);
  padding: 4px 12px;
  border-radius: 999px;
  background: rgba(0, 0, 0, 0.45);
}
</style>

<script setup lang="ts">
import { computed } from 'vue'
import type { Application } from '../services/api'

const props = defineProps<{ app: Application }>()
defineEmits<{ open: [id: string] }>()

// Color estable por aplicación mientras no haya iconos propios.
const hue = computed(() => [...props.app.id].reduce((h, c) => (h * 31 + c.charCodeAt(0)) % 360, 7))
</script>

<template>
  <button class="card" data-focusable :style="{ '--hue': hue }" @click="$emit('open', app.id)">
    <span class="initial">{{ app.name.charAt(0) }}</span>
    <span class="name">{{ app.name }}</span>
  </button>
</template>

<style scoped>
.card {
  flex: 0 0 auto;
  width: 320px;
  height: 180px;
  border-radius: 20px;
  background: linear-gradient(135deg, hsl(var(--hue) 70% 38%), hsl(calc(var(--hue) + 40) 70% 22%));
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  align-items: flex-start;
  padding: 20px 24px;
  text-align: left;
}
.initial { font-size: 64px; font-weight: 700; line-height: 1; opacity: 0.9; }
.name { font-size: 28px; font-weight: 600; }
</style>

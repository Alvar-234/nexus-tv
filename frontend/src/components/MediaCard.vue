<script setup lang="ts">
// Tarjeta de un medio de Jellyfin (v0.4). Se identifica por ID, nunca por ruta.
defineProps<{ id: string; title: string; image?: string }>()
defineEmits<{ play: [id: string] }>()
</script>

<template>
  <button class="media" data-focusable @click="$emit('play', id)">
    <img v-if="image" :src="image" :alt="title" loading="lazy" />
    <span v-else class="placeholder" />
    <span class="title">{{ title }}</span>
  </button>
</template>

<style scoped>
.media {
  flex: 0 0 auto;
  width: 240px;
  display: flex;
  flex-direction: column;
  gap: 12px;
  border-radius: 16px;
  text-align: left;
}
img, .placeholder {
  width: 240px;
  height: 360px;
  border-radius: 16px;
  object-fit: cover;
  background: var(--surface);
}
.title { font-size: var(--fs-small); padding: 0 4px 8px; }
</style>

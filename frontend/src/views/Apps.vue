<script setup lang="ts">
import { nextTick, onMounted } from 'vue'
import AppCard from '../components/AppCard.vue'
import { focusFirst } from '../modules/navigation/focusManager'
import { useSystemStore } from '../stores/system'

const system = useSystemStore()

onMounted(() => nextTick(() => focusFirst('apps-grid')))
</script>

<template>
  <section>
    <h1>Aplicaciones</h1>
    <p v-if="system.error" class="error">{{ system.error }}</p>
    <div class="grid" data-row="apps-grid">
      <AppCard v-for="app in system.applications" :key="app.id" :app="app" @open="system.launch" />
    </div>
  </section>
</template>

<style scoped>
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, 320px);
  gap: 32px;
  padding: 16px 8px;
}
</style>

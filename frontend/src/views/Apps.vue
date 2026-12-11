<script setup lang="ts">
import { X } from 'lucide-vue-next'
import { nextTick, onMounted } from 'vue'
import AppCard from '../components/AppCard.vue'
import { focusFirst } from '../modules/navigation/focusManager'
import { useSystemStore } from '../stores/system'

const system = useSystemStore()

onMounted(() => nextTick(() => focusFirst('apps-grid')))
</script>

<template>
  <section class="apps">
    <h1>Aplicaciones</h1>
    <p v-if="system.error" class="error">{{ system.error }}</p>

    <div v-if="system.openApps.length" class="open" data-row="apps-open">
      <span class="muted">Abiertas:</span>
      <button v-for="app in system.openApps" :key="app.id" class="pill" data-focusable @click="system.close(app.id)">
        <X :size="24" /> Cerrar {{ app.name }}
      </button>
    </div>

    <div class="grid" data-row="apps-grid">
      <AppCard
        v-for="app in system.applications"
        :key="app.id"
        :app="app"
        :open="system.status?.open_apps?.includes(app.id)"
        :loading="system.launching === app.id"
        @open="system.launch"
      />
    </div>
  </section>
</template>

<style scoped>
.apps { height: 100%; overflow-y: auto; scrollbar-width: none; }
.open { display: flex; align-items: center; gap: 16px; padding: 8px; margin-bottom: 8px; flex-wrap: wrap; }
.pill {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 24px;
  border-radius: 999px;
  background: var(--surface);
}
.grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, 320px);
  gap: 32px;
  padding: 16px 8px 48px;
}
</style>

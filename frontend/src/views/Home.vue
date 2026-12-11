<script setup lang="ts">
import { nextTick, onMounted, watch } from 'vue'
import AppCard from '../components/AppCard.vue'
import { focusFirst } from '../modules/navigation/focusManager'
import { useSystemStore } from '../stores/system'

const system = useSystemStore()

const rows = [
  { id: 'streaming', title: 'Películas y series', apps: () => system.streaming },
  { id: 'video', title: 'Videos y directos', apps: () => system.video },
  { id: 'music', title: 'Música', apps: () => system.music },
]

const focusStart = () => nextTick(() => focusFirst(system.openApps.length ? 'home-open' : 'home-streaming'))
onMounted(focusStart)
watch(() => system.applications.length, focusStart)
</script>

<template>
  <section class="home">
    <p v-if="system.error" class="error">{{ system.error }}</p>

    <template v-if="system.openApps.length">
      <h2>Seguir viendo</h2>
      <div class="row" data-row="home-open">
        <AppCard v-for="app in system.openApps" :key="app.id" :app="app" open @open="system.launch" />
      </div>
    </template>

    <template v-for="row in rows" :key="row.id">
      <template v-if="row.apps().length">
        <h2>{{ row.title }}</h2>
        <div class="row" :data-row="`home-${row.id}`">
          <AppCard
            v-for="app in row.apps()"
            :key="app.id"
            :app="app"
            :open="system.status?.open_apps?.includes(app.id)"
            :loading="system.launching === app.id"
            @open="system.launch"
          />
        </div>
      </template>
    </template>
  </section>
</template>

<style scoped>
.home { height: 100%; overflow-y: auto; scrollbar-width: none; padding-bottom: 48px; }
h2 { margin-top: 8px; }
</style>

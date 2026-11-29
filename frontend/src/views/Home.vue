<script setup lang="ts">
import { nextTick, onMounted, watch } from 'vue'
import AppCard from '../components/AppCard.vue'
import { focusFirst } from '../modules/navigation/focusManager'
import { useSystemStore } from '../stores/system'

const system = useSystemStore()

onMounted(() => nextTick(() => focusFirst('home-apps')))
watch(
  () => system.applications.length,
  () => nextTick(() => focusFirst('home-apps')),
)
</script>

<template>
  <section>
    <h1>Hola 👋</h1>

    <h2>Aplicaciones</h2>
    <p v-if="system.error" class="error">{{ system.error }}</p>
    <div class="row" data-row="home-apps">
      <AppCard v-for="app in system.applications" :key="app.id" :app="app" @open="system.launch" />
    </div>

    <h2>Continuar viendo</h2>
    <p class="muted">La biblioteca de Jellyfin llega en la v0.4.</p>
  </section>
</template>

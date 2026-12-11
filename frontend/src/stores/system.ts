import { defineStore } from 'pinia'
import { computed, ref } from 'vue'
import { api, type Application, type Status } from '../services/api'

export const useSystemStore = defineStore('system', () => {
  const online = ref(false)
  const status = ref<Status | null>(null)
  const applications = ref<Application[]>([])
  const error = ref<string | null>(null)
  const launching = ref<string | null>(null)

  const openApps = computed(() =>
    applications.value.filter((a) => status.value?.open_apps?.includes(a.id)),
  )
  const byType = (...types: Application['type'][]) =>
    computed(() => applications.value.filter((a) => types.includes(a.type)))
  const streaming = byType('streaming')
  const video = byType('web', 'native')
  const music = byType('music')

  async function loadApplications() {
    try {
      applications.value = await api.applications()
      error.value = null
    } catch (e) {
      error.value = 'No se pudo conectar con el backend'
      console.error(e)
    }
  }

  async function launch(id: string) {
    launching.value = id
    try {
      await api.launch(id)
      error.value = null
    } catch (e) {
      error.value = 'No se pudo abrir la aplicación'
      console.error(e)
    } finally {
      launching.value = null
    }
  }

  async function close(id: string) {
    try {
      await api.close(id)
    } catch (e) {
      console.error(e)
    }
  }

  return { online, status, applications, error, launching, openApps, streaming, video, music, loadApplications, launch, close }
})

import { defineStore } from 'pinia'
import { ref } from 'vue'
import { api, type Application, type Status } from '../services/api'

export const useSystemStore = defineStore('system', () => {
  const online = ref(false)
  const status = ref<Status | null>(null)
  const applications = ref<Application[]>([])
  const error = ref<string | null>(null)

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
    try {
      await api.launch(id)
    } catch (e) {
      error.value = `No se pudo abrir ${id}`
      console.error(e)
    }
  }

  return { online, status, applications, error, loadApplications, launch }
})

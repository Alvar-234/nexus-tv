import { createPinia } from 'pinia'
import { createApp } from 'vue'
import App from './App.vue'
import { router } from './router'
import './style.css'

const app = createApp(App)

// Registro de errores desde el inicio (v0.1).
app.config.errorHandler = (err, _instance, info) => {
  console.error('[NEXUS TV]', info, err)
}

app.use(createPinia()).use(router).mount('#app')

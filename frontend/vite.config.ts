import vue from '@vitejs/plugin-vue'
import { defineConfig } from 'vite'

// En desarrollo, /api y /ws se redirigen al backend FastAPI (puerto 8000).
export default defineConfig({
  plugins: [vue()],
  server: {
    port: 5173,
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/ws': { target: 'ws://127.0.0.1:8000', ws: true },
    },
  },
})

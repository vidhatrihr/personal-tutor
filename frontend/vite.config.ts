import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

const srcDir = new URL('./src', import.meta.url).pathname

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'VITE_')
  const apiTarget = (env.VITE_API_URL?.trim() || 'http://localhost:8000')
    .replace(/\/api\/?$/, '')
    .replace(/\/+$/, '')

  return {
    plugins: [vue()],
    resolve: {
      alias: {
        '@': srcDir,
      },
    },
    server: {
      proxy: {
        '/api': {
          target: apiTarget,
          changeOrigin: true,
        },
      },
    },
  }
})

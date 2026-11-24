import { defineConfig, loadEnv } from 'vite'
import vue from '@vitejs/plugin-vue'

const srcDir = new URL('./src', import.meta.url).pathname

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, '.', 'VITE_')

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
          target: env.VITE_API_URL ?? 'http://localhost:8000',
          changeOrigin: true,
        },
      },
    },
  }
})

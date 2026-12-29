import react from '@vitejs/plugin-react'
import { defineConfig } from 'vitest/config'

export default defineConfig(({ mode }) => ({
  plugins: [react()],
  // La demo pública puede estar en una subcarpeta, como en GitHub Pages.
  base: mode === 'demo' ? './' : '/',
  server: {
    proxy: {
      '/api': 'http://127.0.0.1:8000',
      '/demo-api': 'http://127.0.0.1:8000',
    },
  },
  // La app se sirve desde el propio ordenador: un solo fichero grande no es un problema.
  build: { chunkSizeWarningLimit: 1000, outDir: mode === 'demo' ? 'dist-demo' : 'dist' },
  test: {
    environment: 'jsdom',
    include: ['src/**/*.test.{ts,tsx}'],
  },
}))

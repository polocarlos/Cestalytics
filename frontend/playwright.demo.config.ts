import { defineConfig } from '@playwright/test'

const PORT = 8789

/** Pruebas de la demo pública. Ejecuta antes «npm run build:demo». */
export default defineConfig({
  testDir: 'e2e',
  testMatch: 'public-demo.spec.ts',
  // Carpeta propia, para poder ejecutarlas a la vez que las de la aplicación.
  outputDir: 'test-results-demo',
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: `http://localhost:${PORT}`,
    locale: 'es-ES',
    channel: process.env.PLAYWRIGHT_CHANNEL,
  },
  webServer: {
    // Solo sirve ficheros, igual que hará el alojamiento.
    command: `npx vite preview --mode demo --port ${PORT} --strictPort`,
    url: `http://localhost:${PORT}`,
  },
})

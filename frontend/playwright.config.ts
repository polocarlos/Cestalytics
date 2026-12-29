import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import path from 'node:path'
import { defineConfig } from '@playwright/test'

const PORT = 8787
const CATALOG_PORT = 8788

// Playwright vuelve a leer este fichero en cada proceso: la carpeta se crea una
// sola vez y se comparte con una variable de entorno.
process.env.E2E_DIR ??= mkdtempSync(path.join(tmpdir(), 'cestalytics-e2e-'))
const workDir = process.env.E2E_DIR

export default defineConfig({
  testDir: 'e2e',
  // Las pruebas comparten la base de datos, así que van de una en una.
  workers: 1,
  forbidOnly: Boolean(process.env.CI),
  use: {
    baseURL: `http://localhost:${PORT}`,
    locale: 'es-ES',
    // Para usar un navegador instalado: PLAYWRIGHT_CHANNEL=msedge
    channel: process.env.PLAYWRIGHT_CHANNEL,
    trace: 'retain-on-failure',
  },
  projects: [
    { name: 'app', testMatch: 'app.spec.ts' },
    // Genera las capturas del README. Es el único caso que usa Internet, para
    // el fondo del mapa.
    {
      name: 'screenshots',
      testMatch: 'screenshots.ts',
      use: { viewport: { width: 1200, height: 860 } },
    },
  ],
  webServer: [
    {
      command: `uv run python -m tests.fake_catalog ${CATALOG_PORT}`,
      cwd: '../backend',
      url: `http://127.0.0.1:${CATALOG_PORT}/`,
    },
    {
      // Sirve la web compilada: ejecuta antes «npm run build».
      command:
        `uv run python -m tests.make_sample_pdfs "${path.join(workDir, 'pdf')}" && ` +
        `uv run uvicorn app.main:app --port ${PORT}`,
      cwd: '../backend',
      url: `http://localhost:${PORT}/api/health`,
      env: {
        CESTALYTICS_DATABASE_PATH: path.join(workDir, 'e2e.db'),
        CESTALYTICS_STATIC_DIR: path.resolve('dist'),
        // Dirección sin servicio: las pruebas nunca llaman a OpenStreetMap.
        CESTALYTICS_NOMINATIM_URL: 'http://127.0.0.1:9',
        // Un catálogo inventado, servido desde este ordenador.
        CESTALYTICS_CATALOG_URL: `http://127.0.0.1:${CATALOG_PORT}`,
      },
    },
  ],
})

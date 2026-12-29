/**
 * Demo pública: la misma web, sin servidor.
 *
 * Lee respuestas ya calculadas con compras inventadas, que genera
 * backend/scripts/export_demo.py. No puede guardar cambios ni recibir ficheros.
 */

// Los mismos valores que usa export_demo.py: el día en el que ocurre la demo y
// cuántas compras al azar hay calculadas.
import settings from './publicDemo.json'

export const isPublicDemo = import.meta.env.MODE === 'demo'

export const REPOSITORY_URL = 'https://github.com/polocarlos/Cestalytics'

/** Hoy, o el día en el que ocurre la demo pública. */
export function getToday(): Date {
  return isPublicDemo ? new Date(`${settings.today}T12:00:00`) : new Date()
}

export function getRandomSeed(): number {
  const seedCount = isPublicDemo ? settings.randomPurchases : 1_000_000
  return 1 + Math.floor(Math.random() * seedCount)
}

/** Convierte «/stores?start=2026-01-01» en «demo-data/stores/start=2026-01-01.json». */
export function getDemoFile(path: string): string {
  const [route = '', query] = path.slice(1).split('?')
  return `demo-data/${query ? `${route}/${query}` : route}.json`
}

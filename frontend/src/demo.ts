/**
 * Modo de datos de ejemplo.
 *
 * La demo tiene su propia API y su propia base de datos. El modo se guarda en la
 * pestaña del navegador, y al cambiarlo se recarga la página para no conservar
 * en memoria nada del modo anterior.
 */

import { isPublicDemo } from './publicDemo'

const STORAGE_KEY = 'cestalytics-demo'

export const isDemo = isPublicDemo || sessionStorage.getItem(STORAGE_KEY) === 'yes'

export const API_BASE = isDemo ? '/demo-api' : '/api'

/** Crea la demo desde cero y entra en ella. */
export async function enterDemo(): Promise<void> {
  const response = await fetch('/demo-api/reload', { method: 'POST' })
  if (!response.ok) {
    throw new Error('No se han podido preparar los datos de ejemplo.')
  }
  sessionStorage.setItem(STORAGE_KEY, 'yes')
  goToStart()
}

export function leaveDemo(): void {
  sessionStorage.removeItem(STORAGE_KEY)
  goToStart()
}

function goToStart() {
  window.location.hash = '/'
  window.location.reload()
}

import { createContext, useContext } from 'react'
import type { Period } from './api/types'
import { toIsoDate } from './format'

export type PeriodPreset = 'all' | 'last-3' | 'last-12' | 'this-year' | 'custom'

export interface PeriodSelection {
  preset: PeriodPreset
  period: Period
}

export const ALL_TIME: PeriodSelection = { preset: 'all', period: { start: null, end: null } }

/** Calcula las fechas de un periodo predefinido. */
export function getPresetPeriod(preset: PeriodPreset, today: Date): Period {
  switch (preset) {
    case 'last-3':
      return { start: toIsoDate(subtractMonths(today, 3)), end: null }
    case 'last-12':
      return { start: toIsoDate(subtractMonths(today, 12)), end: null }
    case 'this-year':
      return { start: `${today.getFullYear()}-01-01`, end: null }
    default:
      return { start: null, end: null }
  }
}

function subtractMonths(date: Date, months: number): Date {
  const result = new Date(date.getFullYear(), date.getMonth() - months, 1)
  // El 31 de mayo menos tres meses es el último día de febrero, no el 3 de marzo.
  const lastDay = new Date(result.getFullYear(), result.getMonth() + 1, 0).getDate()
  result.setDate(Math.min(date.getDate(), lastDay))
  return result
}

interface PeriodContextValue {
  selection: PeriodSelection
  setSelection: (selection: PeriodSelection) => void
}

/** El periodo elegido se comparte para que no cambie al pasar de una pantalla a otra. */
export const PeriodContext = createContext<PeriodContextValue>({
  selection: ALL_TIME,
  setSelection: () => undefined,
})

export const usePeriod = () => useContext(PeriodContext)

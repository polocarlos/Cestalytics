import type { PriceIndex } from './api/types'
import { formatShare } from './format'

export interface IndexComparison {
  start: string
  /** Último mes con dato del INE: comparar meses distintos sería engañoso. */
  end: string
  personalPercent: number
  officialPercent: number
}

export function compareWithOfficial(index: PriceIndex): IndexComparison | null {
  const start = index.months[0]
  const end = index.months.findLast(({ official }) => official !== null)
  if (!start || !end || end.official === null || end.month === start.month) return null
  return {
    start: start.month,
    end: end.month,
    personalPercent: end.personal - 100,
    officialPercent: end.official - 100,
  }
}

/** Escribe un cambio con palabras: «ha subido un 2,5 %». */
export function describePercent(percent: number): string {
  // Menos de una décima se mostraría como «0 %».
  if (Math.abs(percent) < 0.05) return 'no ha cambiado'
  return `${percent > 0 ? 'ha subido' : 'ha bajado'} un ${formatShare(Math.abs(percent) / 100)}`
}

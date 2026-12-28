const STEPS_IN_CENTS = [5, 10, 20, 50, 100, 200, 500, 1000, 2000, 5000]
const MAX_INTERVALS = 5

/**
 * Elige valores redondos y equidistantes, en euros, para el eje de precios.
 * Deja aire por encima y por debajo, también si el precio no ha cambiado nunca.
 */
export function getPriceTicks(cents: number[]): number[] {
  const lowest = Math.min(...cents)
  const highest = Math.max(...cents)
  const margin = Math.max(10, (highest - lowest) * 0.1)
  const from = Math.max(0, lowest - margin)
  const to = highest + margin

  const step = STEPS_IN_CENTS.find((size) => (to - from) / size <= MAX_INTERVALS) ?? to - from
  const ticks: number[] = []
  for (let tick = Math.floor(from / step) * step; tick < to + step; tick += step) {
    ticks.push(tick / 100)
  }
  return ticks
}

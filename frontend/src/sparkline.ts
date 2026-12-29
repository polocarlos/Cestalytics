import type { PricePoint } from './api/types'
import { parseLocalDate } from './format'

export const SPARKLINE_WIDTH = 144
export const SPARKLINE_HEIGHT = 36
const MARGIN = 4
const MIN_DATES = 3

export interface SparklinePoint {
  x: number
  y: number
}

/**
 * Coloca los precios en un gráfico diminuto. Solo usa la unidad y el formato de la
 * última compra: ni un kilo se compara con una unidad, ni una lata con un paquete.
 */
export function getSparklinePoints(prices: PricePoint[]): SparklinePoint[] {
  const latest = prices.at(-1)
  const shown = prices.filter(
    (price) => price.unit === latest?.unit && price.format === latest.format,
  )
  if (new Set(shown.map((price) => price.purchased_at.slice(0, 10))).size < MIN_DATES) return []

  const times = shown.map((price) => parseLocalDate(price.purchased_at).getTime())
  const cents = shown.map((price) => price.price_cents)
  const place = (value: number, values: number[], size: number) => {
    const lowest = Math.min(...values)
    const range = Math.max(...values) - lowest
    // Un precio que nunca ha cambiado se dibuja a media altura.
    return range === 0 ? size / 2 : MARGIN + ((value - lowest) / range) * (size - 2 * MARGIN)
  }
  return shown.map((_, index) => ({
    x: place(times[index] ?? 0, times, SPARKLINE_WIDTH),
    y: SPARKLINE_HEIGHT - place(cents[index] ?? 0, cents, SPARKLINE_HEIGHT),
  }))
}

/** Une los puntos en escalones: el precio se mantiene hasta la compra siguiente. */
export function getStepPath(points: SparklinePoint[]): string {
  const [first, ...rest] = points
  if (!first) return ''
  return `M${first.x} ${first.y}` + rest.map(({ x, y }) => `H${x}V${y}`).join('')
}

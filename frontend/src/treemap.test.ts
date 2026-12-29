import { expect, test } from 'vitest'
import { arrangeTiles } from './treemap'

const AMOUNTS = [120, 900, 340, 75, 560]

test('el área de cada recuadro es proporcional a su importe', () => {
  const total = AMOUNTS.reduce((sum, amount) => sum + amount, 0)
  arrangeTiles(AMOUNTS, 1.8).forEach((tile, index) => {
    expect(tile.width * tile.height).toBeCloseTo((AMOUNTS[index] ?? 0) / total)
    expect(tile.left + tile.width).toBeLessThanOrEqual(1.000001)
    expect(tile.top + tile.height).toBeLessThanOrEqual(1.000001)
  })
})

test('los recuadros no se solapan', () => {
  const tiles = arrangeTiles(AMOUNTS, 0.75)
  tiles.forEach((a, index) => {
    for (const b of tiles.slice(index + 1)) {
      const overlapX = Math.min(a.left + a.width, b.left + b.width) - Math.max(a.left, b.left)
      const overlapY = Math.min(a.top + a.height, b.top + b.height) - Math.max(a.top, b.top)
      expect(Math.min(overlapX, overlapY)).toBeLessThan(0.000001)
    }
  })
})

test('una compra de un solo producto ocupa todo el espacio', () => {
  expect(arrangeTiles([250], 1.8)).toEqual([{ left: 0, top: 0, width: 1, height: 1 }])
})

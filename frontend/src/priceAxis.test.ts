import { expect, test } from 'vitest'
import { getPriceTicks } from './priceAxis'

test('un precio constante no lleva el eje a valores negativos', () => {
  const ticks = getPriceTicks([175, 175])

  expect(ticks[0]).toBeGreaterThan(0)
  expect(ticks[0]).toBeLessThan(1.75)
  expect(ticks.at(-1)).toBeGreaterThan(1.75)
})

test('los valores son redondos y equidistantes', () => {
  expect(getPriceTicks([720, 1108])).toEqual([6, 7, 8, 9, 10, 11, 12])
})

test('el eje nunca baja de cero', () => {
  expect(getPriceTicks([5, 15])[0]).toBe(0)
})

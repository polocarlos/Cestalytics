import { expect, test } from 'vitest'
import type { PricePoint, Unit } from './api/types'
import { getSparklinePoints, getStepPath, SPARKLINE_HEIGHT } from './sparkline'

function makePrice(day: number, cents: number, unit: Unit = 'unit', format = 0): PricePoint {
  const purchased_at = `2026-01-0${day}T10:00:00`
  return { receipt_id: day, purchased_at, unit, price_cents: cents, format }
}

test('necesita tres fechas de la misma unidad', () => {
  expect(getSparklinePoints([])).toEqual([])
  expect(getSparklinePoints([makePrice(1, 100), makePrice(2, 100)])).toEqual([])
  expect(
    getSparklinePoints([makePrice(1, 900, 'kg'), makePrice(2, 100), makePrice(3, 100)]),
  ).toEqual([])
})

test('no mezcla formatos distintos', () => {
  const cans = [makePrice(2, 90), makePrice(3, 90), makePrice(4, 95)]
  const pack = makePrice(1, 792, 'unit', 1)
  expect(getSparklinePoints([pack, ...cans])).toEqual(getSparklinePoints(cans))
})

test('un precio mayor queda más arriba y uno constante, en el centro', () => {
  const rising = getSparklinePoints([makePrice(1, 100), makePrice(2, 150), makePrice(3, 200)])
  expect(rising.map(({ y }) => y)).toEqual([32, 18, 4])

  const constant = getSparklinePoints([makePrice(1, 100), makePrice(2, 100), makePrice(3, 100)])
  expect(constant.every(({ y }) => y === SPARKLINE_HEIGHT / 2)).toBe(true)
})

test('une los precios en escalones', () => {
  const points = [
    { x: 0, y: 30 },
    { x: 10, y: 20 },
  ]
  expect(getStepPath(points)).toBe('M0 30H10V20')
})

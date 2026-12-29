import { expect, test } from 'vitest'
import type { PriceIndex } from './api/types'
import { compareWithOfficial, describePercent } from './priceIndex'

function makeIndex(values: [string, number, number | null][]): PriceIndex {
  const months = values.map(([month, personal, official]) => ({
    month,
    personal,
    official,
    product_count: 20,
  }))
  return { months, products: [], spending_share: 0.5 }
}

test('compara hasta el último mes publicado por el INE', () => {
  const index = makeIndex([
    ['2026-01', 100, 100],
    ['2026-02', 103, 101],
    ['2026-03', 109, null],
  ])
  expect(compareWithOfficial(index)).toEqual({
    start: '2026-01',
    end: '2026-02',
    personalPercent: 3,
    officialPercent: 1,
  })
})

test('sin ningún mes que comparar no hay resultado', () => {
  expect(compareWithOfficial(makeIndex([['2026-01', 100, 100]]))).toBeNull()
})

test('describe el cambio con palabras', () => {
  expect(describePercent(2.5)).toMatch(/^ha subido un 2,5\s%$/)
  expect(describePercent(-1)).toMatch(/^ha bajado un 1\s%$/)
  expect(describePercent(0.04)).toBe('no ha cambiado')
})

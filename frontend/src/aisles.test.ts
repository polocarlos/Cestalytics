import { expect, test } from 'vitest'
import { AISLES, getAisle, sumByAisle } from './aisles'

test('cada categoría está en un solo pasillo', () => {
  const keys = AISLES.flatMap((aisle) => aisle.categoryKeys)
  expect(new Set(keys).size).toBe(keys.length)
  expect(getAisle('bread').name).toBe('Panadería')
})

test('lo que no tiene categoría va a «Otros»', () => {
  expect(getAisle(null).key).toBe('otros')
  expect(getAisle('categoria_futura').key).toBe('otros')
})

test('suma las categorías del mismo pasillo y descarta lo devuelto', () => {
  const totals = sumByAisle([
    { categoryKey: 'meat', cents: 400 },
    { categoryKey: 'milk_eggs', cents: 300 },
    { categoryKey: 'deli', cents: 200 },
    { categoryKey: 'fish', cents: -100 },
  ])
  expect(totals.map(({ aisle, cents }) => [aisle.key, cents])).toEqual([
    ['lacteos-y-charcuteria', 500],
    ['carne', 400],
  ])
})

import { expect, test } from 'vitest'
import type { Category, Product, ProductPriceChange } from './api/types'
import { groupByAisle, matchesPrice, matchesSearch } from './productFilters'

const CATEGORIES: Category[] = [
  { id: 1, key: 'milk_eggs', name: 'Leche y huevos', group_name: '', is_essential: true },
  { id: 2, key: 'deli', name: 'Embutidos y quesos', group_name: '', is_essential: false },
  { id: 3, key: 'fish', name: 'Pescado y marisco', group_name: '', is_essential: true },
]

function getCategoryKey(categoryId: number | null) {
  return CATEGORIES.find(({ id }) => id === categoryId)?.key ?? null
}

function makeProduct(name: string, categoryId: number | null, cents: number): Product {
  return {
    id: cents,
    chain: 'mercadona',
    display_name: name,
    raw_names: [name.toUpperCase()],
    category_id: categoryId,
    category_source: 'rule',
    variable_weight: false,
    variable_weight_source: 'rule',
    spent_cents: cents,
    receipt_count: 1,
    last_purchased_at: '2026-01-01T10:00:00',
    prices: [],
  }
}

test('reúne los productos por pasillos, de mayor a menor gasto', () => {
  const products = [
    makeProduct('Merluza', 3, 700),
    makeProduct('Leche', 1, 300),
    makeProduct('Queso', 2, 500),
    makeProduct('Cosa rara', null, 100),
  ]
  const aisles = groupByAisle(products, CATEGORIES, getCategoryKey)

  expect(aisles.map(({ aisle, cents }) => [aisle.name, cents])).toEqual([
    ['Lácteos y charcutería', 800],
    ['Pescado', 700],
    ['Otros y sin clasificar', 100],
  ])
  expect(aisles[0]?.categories.map(({ name, count }) => [name, count])).toEqual([
    ['Leche y huevos', 1],
    ['Embutidos y quesos', 1],
  ])
  expect(aisles[2]?.categories[0]?.filter).toBe('ninguna')
})

test('la búsqueda no distingue acentos ni mayúsculas', () => {
  expect(matchesSearch(makeProduct('Piña en rodajas', 1, 100), 'PINA')).toBe(true)
  expect(matchesSearch(makeProduct('Piña en rodajas', 1, 100), 'melón')).toBe(false)
})

test('el filtro de precio deja fuera lo que no ha cambiado', () => {
  const rise = { percent: 5 } as ProductPriceChange
  expect(matchesPrice(rise, 'sube')).toBe(true)
  expect(matchesPrice(rise, 'baja')).toBe(false)
  expect(matchesPrice(undefined, 'sube')).toBe(false)
  expect(matchesPrice(undefined, '')).toBe(true)
})

import { expect, test } from 'vitest'
import type { CatalogProduct } from './api/types'
import { describeReferencePrice, describeSize } from './catalog'

function makeProduct(changes: Partial<CatalogProduct>): CatalogProduct {
  return {
    id: '1',
    name: 'Producto inventado',
    packaging: null,
    price_cents: 100,
    reference_price_cents: 260,
    reference_unit: 'kg',
    size_milli: 1200,
    size_unit: 'l',
    pack_count: null,
    is_approximate: false,
    is_available: true,
    ...changes,
  }
}

test('describe el tamaño con la unidad más cómoda', () => {
  expect(describeSize(makeProduct({ pack_count: 6 }))).toBe('6 uds., 1,2 l')
  expect(describeSize(makeProduct({ pack_count: 6, packaging: 'Pack-6' }))).toBe('6 uds., 1,2 l')
  expect(describeSize(makeProduct({ size_milli: 500, size_unit: 'kg' }))).toBe('500 g')
  expect(describeSize(makeProduct({ packaging: 'Bote', size_milli: null }))).toBe('Bote')
  expect(describeSize(makeProduct({ size_milli: 6000, size_unit: 'ud', pack_count: 6 }))).toBe(
    '6 uds.',
  )
})

test('describe el precio de referencia', () => {
  expect(describeReferencePrice(makeProduct({}))).toMatch(/^2,60\s€\/kg$/)
  expect(describeReferencePrice(makeProduct({ reference_unit: 'lv' }))).toMatch(/lavado$/)
  expect(describeReferencePrice(makeProduct({ reference_price_cents: null }))).toBe('')
})

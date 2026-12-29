import { expect, test } from 'vitest'
import { getDemoFile } from './publicDemo'

test('cada consulta tiene su fichero', () => {
  expect(getDemoFile('/products')).toBe('demo-data/products.json')
  expect(getDemoFile('/receipts/12')).toBe('demo-data/receipts/12.json')
  expect(getDemoFile('/stores?start=2026-01-01')).toBe('demo-data/stores/start=2026-01-01.json')
  // Un periodo sin límites deja la dirección acabada en «?».
  expect(getDemoFile('/analytics/summary?')).toBe('demo-data/analytics/summary.json')
})

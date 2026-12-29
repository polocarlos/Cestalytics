import { expect, test } from 'vitest'
import type { ReceiptLine } from './api/types'
import {
  formatChange,
  formatDate,
  formatMoney,
  formatMonth,
  formatQuantity,
  formatVatRate,
  listMonths,
} from './format'

/** Intl separa la cifra y el símbolo con un espacio que no se parte. */
const plain = (text: string) => text.replace(/\u00a0/g, ' ')

test('los cambios llevan siempre su signo', () => {
  expect(plain(formatChange(50.8))).toBe('+50,8 %')
  expect(plain(formatChange(-7.1))).toBe('−7,1 %')
})

const LINE: ReceiptLine = {
  product_id: 1,
  raw_name: 'TOMATE FICTICIO',
  quantity_milli: 308,
  unit: 'kg',
  unit_price_cents: 250,
  unit_price_source: 'printed',
  amount_cents: 77,
  vat_rate_bp: null,
  vat_source: null,
}

test('muestra el dinero en formato español', () => {
  expect(plain(formatMoney(123456))).toBe('1.234,56 €')
  expect(plain(formatMoney(-350))).toBe('-3,50 €')
})

test('muestra los tipos de IVA con y sin decimales', () => {
  expect(plain(formatVatRate(750))).toBe('7,5 %')
  expect(plain(formatVatRate(2100))).toBe('21 %')
})

test('una fecha sin hora no cambia de día', () => {
  expect(formatDate('2026-11-03')).toBe('3 nov 2026')
  expect(formatMonth('2026-11')).toBe('noviembre de 2026')
})

test('describe la cantidad según la unidad', () => {
  expect(plain(formatQuantity(LINE))).toBe('0,308 kg × 2,50 €/kg')
  expect(plain(formatQuantity({ ...LINE, unit: 'unit', quantity_milli: 2000 }))).toBe('2 × 2,50 €')
})

test('enumera los meses al cambiar de año', () => {
  expect(listMonths('2025-11', '2026-02')).toEqual(['2025-11', '2025-12', '2026-01', '2026-02'])
})

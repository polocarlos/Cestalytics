import { expect, test } from 'vitest'
import { getPresetPeriod } from './period'

test('calcula los periodos desde la fecha de hoy', () => {
  const today = new Date(2026, 11, 28)

  expect(getPresetPeriod('last-3', today).start).toBe('2026-09-28')
  expect(getPresetPeriod('last-12', today).start).toBe('2025-12-28')
  expect(getPresetPeriod('this-year', today).start).toBe('2026-01-01')
  expect(getPresetPeriod('all', today)).toEqual({ start: null, end: null })
})

test('ajusta los meses con menos días', () => {
  expect(getPresetPeriod('last-3', new Date(2026, 4, 31)).start).toBe('2026-02-28')
})

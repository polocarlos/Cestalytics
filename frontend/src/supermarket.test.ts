import { expect, test } from 'vitest'
import type { Store } from './api/types'
import { getStoreAddress, getStoreName } from './supermarket'

const STORE: Store = {
  id: 1,
  chain: 'mercadona',
  name: null,
  address: 'C/ INVENTADA, 12',
  postal_code: '46999',
  city: 'VILLAEJEMPLO',
}

test('una tienda sin dirección se identifica por su nombre corto', () => {
  const store = {
    ...STORE,
    chain: 'consum',
    name: 'V.Ejemplo',
    address: '',
    postal_code: '',
    city: '',
  }
  expect(getStoreName(store)).toBe('V.Ejemplo')
  expect(getStoreAddress(store)).toBe('V.Ejemplo')
})

test('con dirección, se muestra completa', () => {
  expect(getStoreAddress(STORE)).toBe('C/ INVENTADA, 12, 46999 VILLAEJEMPLO')
})

import { expect, test } from 'vitest'
import { getProductIcon } from './productIcon'

test('el nombre concreta el dibujo dentro de su categoría', () => {
  expect(getProductIcon('fruit_vegetables', 'Champiñon bandeja')).toBe('mushrooms')
  expect(getProductIcon('milk_eggs', '12 huevos camperos')).toBe('eggs')
  // El tomate frito es de despensa: no se dibuja como un tomate fresco.
  expect(getProductIcon('pantry', 'Tomate frito')).toBe('jar')
})

test('sin una palabra conocida se usa el dibujo de la categoría', () => {
  expect(getProductIcon('fruit_vegetables', 'Aguacate')).toBe('crate')
  expect(getProductIcon(null, 'Cosa rara')).toBe('bag')
})

import type { CSSProperties } from 'react'

/**
 * Los pasillos reúnen las categorías en pocos grupos, para que cada uno tenga un
 * color reconocible. Solo afectan a cómo se muestran los datos.
 */
export interface Aisle {
  key: string
  name: string
  /** Variable definida en tokens.css. */
  color: string
  categoryKeys: string[]
}

const OTHER_AISLE: Aisle = {
  key: 'otros',
  name: 'Otros y sin clasificar',
  color: 'var(--aisle-other)',
  categoryKeys: ['other'],
}

export const AISLES: Aisle[] = [
  {
    key: 'fruta-y-verdura',
    name: 'Fruta y verdura',
    color: 'var(--aisle-produce)',
    categoryKeys: ['fruit_vegetables'],
  },
  { key: 'carne', name: 'Carne', color: 'var(--aisle-meat)', categoryKeys: ['meat'] },
  { key: 'pescado', name: 'Pescado', color: 'var(--aisle-fish)', categoryKeys: ['fish'] },
  {
    key: 'lacteos-y-charcuteria',
    name: 'Lácteos y charcutería',
    color: 'var(--aisle-dairy)',
    categoryKeys: ['milk_eggs', 'yogurt_desserts', 'deli'],
  },
  {
    key: 'panaderia',
    name: 'Panadería',
    color: 'var(--aisle-bakery)',
    categoryKeys: ['bread', 'pastries'],
  },
  {
    key: 'despensa',
    name: 'Despensa',
    color: 'var(--aisle-pantry)',
    categoryKeys: ['legumes_rice_pasta', 'oil', 'pantry', 'breakfast', 'preserves'],
  },
  {
    key: 'dulces-y-aperitivos',
    name: 'Dulces y aperitivos',
    color: 'var(--aisle-snacks)',
    categoryKeys: ['sweets_snacks'],
  },
  {
    key: 'frutos-secos',
    name: 'Frutos secos',
    color: 'var(--aisle-nuts)',
    categoryKeys: ['nuts'],
  },
  {
    key: 'preparados-y-congelados',
    name: 'Preparados y congelados',
    color: 'var(--aisle-prepared)',
    categoryKeys: ['prepared', 'frozen'],
  },
  {
    key: 'bebidas',
    name: 'Bebidas',
    color: 'var(--aisle-drinks)',
    categoryKeys: ['drinks', 'alcohol', 'water'],
  },
  {
    key: 'higiene-y-hogar',
    name: 'Higiene y hogar',
    color: 'var(--aisle-home)',
    categoryKeys: ['hygiene', 'personal_care', 'cleaning_home'],
  },
  OTHER_AISLE,
]

/** Sin categoría, o con una que todavía no tiene pasillo, va a «Otros». */
export function getAisle(categoryKey: string | null): Aisle {
  return (
    AISLES.find((aisle) => categoryKey !== null && aisle.categoryKeys.includes(categoryKey)) ??
    OTHER_AISLE
  )
}

/**
 * Da a un elemento el color de su pasillo. Los estilos usan «--aisle» en los
 * dibujos y «--aisle-muted», más apagado, en rótulos, bloques y gráficos.
 */
export function getAisleStyle(aisle: Aisle): CSSProperties {
  return {
    '--aisle': aisle.color,
    '--aisle-muted': `color-mix(in oklab, ${aisle.color} 62%, var(--color-aisle-base))`,
  } as CSSProperties
}

export interface AisleSpending {
  aisle: Aisle
  cents: number
}

/** Suma por pasillo, de mayor a menor. Lo que queda en cero o negativo no se muestra. */
export function sumByAisle(items: { categoryKey: string | null; cents: number }[]) {
  const totals = new Map<Aisle, number>()
  for (const { categoryKey, cents } of items) {
    const aisle = getAisle(categoryKey)
    totals.set(aisle, (totals.get(aisle) ?? 0) + cents)
  }
  return [...totals]
    .map(([aisle, cents]): AisleSpending => ({ aisle, cents }))
    .filter(({ cents }) => cents > 0)
    .sort((a, b) => b.cents - a.cents)
}

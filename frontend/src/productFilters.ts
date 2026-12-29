import type { Category, Product, ProductPriceChange } from './api/types'
import { type Aisle, getAisle } from './aisles'

/** Valor del filtro de categoría para lo que está sin clasificar. */
export const WITHOUT_CATEGORY = 'ninguna'

export interface CategoryProducts {
  /** Valor del filtro: el número de la categoría o «ninguna». */
  filter: string
  name: string
  count: number
}

export interface AisleProducts {
  aisle: Aisle
  products: Product[]
  cents: number
  categories: CategoryProducts[]
}

export type PriceFilter = '' | 'sube' | 'baja'

/** Dónde buscar: en todo, en un pasillo entero o en una de sus categorías. */
export type Place = { kind: 'todo' } | { kind: 'pasillo' | 'categoria'; value: string }

export function findChange(product: Product, changes: ProductPriceChange[]) {
  const unit = product.prices.at(-1)?.unit
  return changes.find((item) => item.product_id === product.id && item.unit === unit)
}

export function groupByAisle(
  products: Product[],
  categories: Category[],
  getCategoryKey: (categoryId: number | null) => string | null,
): AisleProducts[] {
  const groups = Map.groupBy(products, ({ category_id }) => getAisle(getCategoryKey(category_id)))
  return [...groups]
    .map(([aisle, members]) => ({
      aisle,
      products: members,
      cents: members.reduce((sum, product) => sum + product.spent_cents, 0),
      categories: countByCategory(members, categories),
    }))
    .sort((a, b) => b.cents - a.cents)
}

/** Categorías con productos, por orden alfabético. Lo que falta por clasificar va al final. */
function countByCategory(products: Product[], categories: Category[]): CategoryProducts[] {
  const counts = new Map<number | null, number>()
  for (const { category_id } of products) {
    counts.set(category_id, (counts.get(category_id) ?? 0) + 1)
  }
  const classified = categories.flatMap(({ id, name }) => {
    const count = counts.get(id)
    return count ? [{ filter: String(id), name, count }] : []
  })
  const unclassified = counts.get(null)
  return unclassified
    ? [...classified, { filter: WITHOUT_CATEGORY, name: 'Sin clasificar', count: unclassified }]
    : classified
}

export function matchesPrice(change: ProductPriceChange | undefined, filter: PriceFilter): boolean {
  if (filter === 'sube') return change !== undefined && change.percent > 0
  if (filter === 'baja') return change !== undefined && change.percent < 0
  return true
}

export function matchesSearch(product: Product, search: string): boolean {
  const wanted = normalize(search)
  return [product.display_name, ...product.raw_names].some((name) =>
    normalize(name).includes(wanted),
  )
}

/** Permite buscar «pina» y encontrar «Piña». */
function normalize(text: string): string {
  return text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
}

export function matchesCategory(product: Product, filter: string): boolean {
  if (filter === '') return true
  if (filter === WITHOUT_CATEGORY) return product.category_id === null
  return String(product.category_id) === filter
}

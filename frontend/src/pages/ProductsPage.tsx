import { Fragment } from 'react'
import { Link, useSearchParams } from 'react-router'
import {
  useCatalog,
  useCategories,
  useCategoryKeys,
  usePriceChanges,
  useProducts,
} from '../api/queries'
import type { Category, Product, ProductPriceChange } from '../api/types'
import { type Aisle, getAisle, getAisleStyle } from '../aisles'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { ProductIcon } from '../components/ProductIcon'
import { QueryState } from '../components/QueryState'
import { Sparkline } from '../components/Sparkline'
import { formatDate, formatMoney, formatShare } from '../format'
import { ALL_TIME } from '../period'

const WITHOUT_CATEGORY = 'ninguna'
/** Productos de cada pasillo cuando se ven todos a la vez. */
const PRODUCTS_PER_AISLE = 8

interface CategoryProducts {
  /** Valor del filtro: el número de la categoría o «ninguna». */
  filter: string
  name: string
  count: number
}

interface AisleProducts {
  aisle: Aisle
  products: Product[]
  cents: number
  categories: CategoryProducts[]
}

type PriceFilter = '' | 'sube' | 'baja'

export function ProductsPage() {
  const products = useProducts()
  const categories = useCategories()

  return (
    <QueryState query={products}>
      {(data) =>
        data.length === 0 ? (
          <EmptyState pageName="Productos" />
        ) : (
          <ProductList products={data} categories={categories.data ?? []} />
        )
      }
    </QueryState>
  )
}

function ProductList({ products, categories }: { products: Product[]; categories: Category[] }) {
  // Los filtros van en la dirección para poder enlazarlos desde otras pantallas.
  const [parameters, setParameters] = useSearchParams()
  const search = parameters.get('buscar') ?? ''
  const categoryFilter = parameters.get('categoria') ?? ''
  const aisleFilter = parameters.get('pasillo') ?? ''
  const priceFilter = (parameters.get('precio') ?? '') as PriceFilter
  const getCategoryKey = useCategoryKeys()
  const { data: changes = [] } = usePriceChanges(ALL_TIME.period)

  const changeFilter = (name: string, value: string) => {
    const updated = new URLSearchParams(parameters)
    if (value) updated.set(name, value)
    else updated.delete(name)
    setParameters(updated, { replace: true })
  }
  /** Se elige un pasillo entero o una de sus categorías, nunca las dos cosas. */
  const choosePlace = (place: Place) => {
    const updated = new URLSearchParams(parameters)
    updated.delete('pasillo')
    updated.delete('categoria')
    if (place.kind !== 'todo') updated.set(place.kind, place.value)
    setParameters(updated, { replace: true })
  }

  const matching = products.filter(
    (product) =>
      matchesSearch(product, search) && matchesPrice(findChange(product, changes), priceFilter),
  )
  const allAisles = groupByAisle(matching, categories, getCategoryKey)
  const visibleAisles = groupByAisle(
    matching.filter(
      (product) =>
        matchesCategory(product, categoryFilter) &&
        (aisleFilter === '' || getAisle(getCategoryKey(product.category_id)).key === aisleFilter),
    ),
    categories,
    getCategoryKey,
  )
  const visibleCount = visibleAisles.reduce((sum, aisle) => sum + aisle.products.length, 0)
  const isOverview = [search, categoryFilter, aisleFilter, priceFilter].every((f) => f === '')

  return (
    <>
      <PageHeader
        name="Productos"
        lead={
          <span role="status">
            {visibleCount === 1 ? '1 producto' : `${visibleCount} productos`}, de mayor a menor
            gasto
          </span>
        }
        controls={
          <div className="filters">
            <label>
              Buscar
              <input
                type="search"
                value={search}
                onChange={(event) => changeFilter('buscar', event.target.value)}
              />
            </label>
            <label>
              Precio
              <select
                value={priceFilter}
                onChange={(event) => changeFilter('precio', event.target.value)}
              >
                <option value="">Todos</option>
                <option value="sube">Ha subido</option>
                <option value="baja">Ha bajado</option>
              </select>
            </label>
            <PlaceSelect
              aisles={allAisles}
              value={categoryFilter ? `categoria:${categoryFilter}` : `pasillo:${aisleFilter}`}
              onChoose={choosePlace}
            />
          </div>
        }
      />
      <div className="aisle-columns">
        <AisleDirectory
          aisles={allAisles}
          selectedAisle={aisleFilter}
          selectedCategory={categoryFilter}
          onChoose={choosePlace}
        />
        <div>
          <CatalogNotice />
          {visibleAisles.map((aisle) => (
            <AisleSection
              key={aisle.aisle.key}
              {...aisle}
              categoryName={categoryFilter ? aisle.categories[0]?.name : undefined}
              limit={isOverview ? PRODUCTS_PER_AISLE : Infinity}
              onShowAll={() => choosePlace({ kind: 'pasillo', value: aisle.aisle.key })}
            />
          ))}
          {visibleCount === 0 && <p>Ningún producto coincide con estos filtros.</p>}
        </div>
      </div>
    </>
  )
}

/** Invita a descargar el catálogo o a resolver lo que quede pendiente. */
function CatalogNotice() {
  const { data: catalog } = useCatalog()
  if (catalog === undefined) return null
  const text =
    catalog === null
      ? 'Completa tus productos con su nombre, formato y precio actual.'
      : catalog.pending_count === 1
        ? 'Queda 1 producto por confirmar en el catálogo.'
        : `Quedan ${catalog.pending_count} productos por confirmar en el catálogo.`
  return (
    <p className="catalog-notice">
      {catalog?.pending_count !== 0 && `${text} `}
      <Link to="/catalogo">Catálogo de Mercadona</Link>
    </p>
  )
}

type Place = { kind: 'todo' } | { kind: 'pasillo' | 'categoria'; value: string }

interface AisleDirectoryProps {
  aisles: AisleProducts[]
  selectedAisle: string
  selectedCategory: string
  onChoose: (place: Place) => void
}

/** Pasillos y, dentro del elegido, sus categorías. */
function AisleDirectory(props: AisleDirectoryProps) {
  const { aisles, selectedAisle, selectedCategory, onChoose } = props
  return (
    <nav className="aisle-directory" aria-label="Pasillos y categorías">
      <button
        type="button"
        aria-pressed={selectedAisle === '' && selectedCategory === ''}
        onClick={() => onChoose({ kind: 'todo' })}
      >
        Todos los pasillos
      </button>
      <ul>
        {aisles.map(({ aisle, products, categories }) => {
          const hasSelectedCategory = categories.some(({ filter }) => filter === selectedCategory)
          const isOpen = selectedAisle === aisle.key || hasSelectedCategory
          // Con una sola categoría, el segundo nivel repetiría el primero.
          const hasLevels = categories.length > 1
          return (
            <li key={aisle.key}>
              <button
                type="button"
                aria-pressed={selectedAisle === aisle.key}
                aria-expanded={hasLevels ? isOpen : undefined}
                onClick={() => onChoose({ kind: 'pasillo', value: aisle.key })}
              >
                <ProductIcon categoryKey={aisle.categoryKeys[0] ?? null} />
                <span>{aisle.name}</span>
                <span className="aisle-directory-count">{products.length}</span>
              </button>
              {isOpen && hasLevels && (
                <ul className="aisle-directory-categories">
                  {categories.map(({ filter, name, count }) => (
                    <li key={filter}>
                      <button
                        type="button"
                        aria-pressed={selectedCategory === filter}
                        onClick={() => onChoose({ kind: 'categoria', value: filter })}
                      >
                        <span>{name}</span>
                        <span className="aisle-directory-count">{count}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          )
        })}
      </ul>
    </nav>
  )
}

interface PlaceSelectProps {
  aisles: AisleProducts[]
  value: string
  onChoose: (place: Place) => void
}

/** El mismo directorio en un desplegable, para pantallas estrechas. */
function PlaceSelect({ aisles, value, onChoose }: PlaceSelectProps) {
  return (
    <label className="place-select">
      Pasillo o categoría
      <select
        value={value}
        onChange={(event) => {
          const [kind, chosen = ''] = event.target.value.split(':')
          if (chosen === '') onChoose({ kind: 'todo' })
          else onChoose({ kind: kind === 'categoria' ? 'categoria' : 'pasillo', value: chosen })
        }}
      >
        <option value="pasillo:">Todos los pasillos</option>
        {aisles.map(({ aisle, products, categories }) => (
          <Fragment key={aisle.key}>
            <option value={`pasillo:${aisle.key}`} className="aisle-option">
              {aisle.name} ({products.length})
            </option>
            {categories.length > 1 &&
              categories.map(({ filter, name, count }) => (
                // Los espacios marcan el segundo nivel en las listas del sistema.
                <option key={filter} value={`categoria:${filter}`}>
                  {'\u00a0\u00a0\u00a0'}
                  {name} ({count})
                </option>
              ))}
          </Fragment>
        ))}
      </select>
    </label>
  )
}

interface AisleSectionProps extends AisleProducts {
  /** Si se ha elegido una categoría, el rótulo la añade al pasillo. */
  categoryName: string | undefined
  limit: number
  onShowAll: () => void
}

function AisleSection(props: AisleSectionProps) {
  const { aisle, products, cents, categoryName, limit, onShowAll } = props
  const { data: changes } = usePriceChanges(ALL_TIME.period)
  const titleId = `pasillo-${aisle.key}`
  return (
    <section className="aisle" style={getAisleStyle(aisle)} aria-labelledby={titleId}>
      <div className="aisle-sign">
        <h2 id={titleId}>
          {categoryName && categoryName !== aisle.name
            ? `${aisle.name}: ${categoryName}`
            : aisle.name}
        </h2>
        <span className="number">{formatMoney(cents)}</span>
      </div>
      <table className="aisle-table">
        <colgroup>
          <col />
          <col className="optional-column aisle-chart-column" />
          <col className="optional-column aisle-change-column" />
          <col className="aisle-price-column" />
          <col className="optional-column aisle-spent-column" />
        </colgroup>
        <thead>
          <tr>
            <th scope="col">Producto</th>
            <th scope="col" className="optional-column">
              Evolución
            </th>
            <th scope="col" className="optional-column">
              Cambio
            </th>
            <th scope="col" className="number">
              Último precio
            </th>
            <th scope="col" className="number optional-column">
              Gasto
            </th>
          </tr>
        </thead>
        <tbody>
          {products.slice(0, limit).map((product) => (
            <ProductRow key={product.id} product={product} changes={changes ?? []} />
          ))}
        </tbody>
      </table>
      {products.length > limit && (
        <button type="button" className="link-button aisle-more" onClick={onShowAll}>
          Ver los {products.length} de {aisle.name}
        </button>
      )}
    </section>
  )
}

function ProductRow({ product, changes }: { product: Product; changes: ProductPriceChange[] }) {
  const getCategoryKey = useCategoryKeys()
  const latest = product.prices.at(-1)
  const isTray = product.variable_weight && latest?.unit === 'unit'
  return (
    <tr>
      <td>
        <div className="with-icon">
          <ProductIcon
            categoryKey={getCategoryKey(product.category_id)}
            productName={product.display_name}
          />
          <div>
            <Link to={`/productos/${product.id}`}>{product.display_name}</Link>
            <span className="row-detail">
              {product.receipt_count === 1 ? '1 ticket' : `${product.receipt_count} tickets`}, el
              último el {formatDate(product.last_purchased_at)}
            </span>
          </div>
        </div>
      </td>
      <td className="optional-column">
        <Sparkline prices={product.prices} isVariable={isTray} />
      </td>
      <td className="optional-column">{describeChange(product, changes)}</td>
      <td className="number row-price">
        {latest && (
          <>
            {formatMoney(latest.price_cents)}
            <span className="row-detail">{describeUnit(latest.unit, isTray)}</span>
          </>
        )}
      </td>
      <td className="number optional-column">{formatMoney(product.spent_cents)}</td>
    </tr>
  )
}

function describeUnit(unit: 'unit' | 'kg', isTray: boolean): string {
  if (unit === 'kg') return 'el kilo'
  return isTray ? 'la bandeja' : 'la unidad'
}

/** Compara la primera compra con la última, igual que las etiquetas del resumen. */
function describeChange(product: Product, changes: ProductPriceChange[]) {
  const change = findChange(product, changes)
  if (!change) {
    return (
      <span className="muted">{product.variable_weight ? 'Sin cambio claro' : 'Sin cambio'}</span>
    )
  }
  const isRise = change.percent > 0
  return (
    <strong className={isRise ? 'price-up' : 'price-down'}>
      <span aria-hidden="true">{isRise ? '▲' : '▼'}</span> {isRise ? 'Sube' : 'Baja'}{' '}
      {formatShare(Math.abs(change.percent) / 100)}
    </strong>
  )
}

function findChange(product: Product, changes: ProductPriceChange[]) {
  const unit = product.prices.at(-1)?.unit
  return changes.find((item) => item.product_id === product.id && item.unit === unit)
}

function groupByAisle(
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

function matchesPrice(change: ProductPriceChange | undefined, filter: PriceFilter): boolean {
  if (filter === 'sube') return change !== undefined && change.percent > 0
  if (filter === 'baja') return change !== undefined && change.percent < 0
  return true
}

function matchesSearch(product: Product, search: string): boolean {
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

function matchesCategory(product: Product, filter: string): boolean {
  if (filter === '') return true
  if (filter === WITHOUT_CATEGORY) return product.category_id === null
  return String(product.category_id) === filter
}

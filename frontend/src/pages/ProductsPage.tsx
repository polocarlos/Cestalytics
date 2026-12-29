import { Link, useSearchParams } from 'react-router'
import { useCategories, useCategoryKeys, usePriceChanges, useProducts } from '../api/queries'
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

interface AisleProducts {
  aisle: Aisle
  products: Product[]
  cents: number
}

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
  const getCategoryKey = useCategoryKeys()

  const changeFilter = (name: string, value: string) => {
    const updated = new URLSearchParams(parameters)
    if (value) updated.set(name, value)
    else updated.delete(name)
    // Una categoría ya pertenece a un pasillo: combinarlos podría no dar nada.
    if (name === 'categoria') updated.delete('pasillo')
    setParameters(updated, { replace: true })
  }

  const matching = products.filter(
    (product) => matchesSearch(product, search) && matchesCategory(product, categoryFilter),
  )
  const allAisles = groupByAisle(matching, getCategoryKey)
  const visibleAisles = allAisles.filter(
    ({ aisle }) => aisleFilter === '' || aisle.key === aisleFilter,
  )
  const visibleCount = visibleAisles.reduce((sum, aisle) => sum + aisle.products.length, 0)
  const isOverview = search === '' && categoryFilter === '' && aisleFilter === ''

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
              Categoría
              <select
                value={categoryFilter}
                onChange={(event) => changeFilter('categoria', event.target.value)}
              >
                <option value="">Todas</option>
                <option value={WITHOUT_CATEGORY}>Sin clasificar</option>
                {categories.map((category) => (
                  <option key={category.id} value={category.id}>
                    {category.name}
                  </option>
                ))}
              </select>
            </label>
          </div>
        }
      />
      <div className="aisle-columns">
        <AisleDirectory
          aisles={allAisles}
          selected={aisleFilter}
          onSelect={(key) => changeFilter('pasillo', key)}
        />
        <div>
          {visibleAisles.map((aisle) => (
            <AisleSection
              key={aisle.aisle.key}
              {...aisle}
              limit={isOverview ? PRODUCTS_PER_AISLE : Infinity}
              onShowAll={() => changeFilter('pasillo', aisle.aisle.key)}
            />
          ))}
          {visibleCount === 0 && <p>Ningún producto coincide con estos filtros.</p>}
        </div>
      </div>
    </>
  )
}

interface AisleDirectoryProps {
  aisles: AisleProducts[]
  selected: string
  onSelect: (key: string) => void
}

/** El directorio que cuelga a la entrada: lleva a cada pasillo. */
function AisleDirectory({ aisles, selected, onSelect }: AisleDirectoryProps) {
  const getCategoryKey = useCategoryKeys()
  return (
    <nav className="aisle-directory" aria-label="Pasillos">
      <button type="button" aria-pressed={selected === ''} onClick={() => onSelect('')}>
        Todos los pasillos
      </button>
      {aisles.map(({ aisle, products }) => (
        <button
          key={aisle.key}
          type="button"
          aria-pressed={selected === aisle.key}
          onClick={() => onSelect(aisle.key)}
        >
          <ProductIcon
            categoryKey={getCategoryKey(products[0]?.category_id ?? null)}
            productName={products[0]?.display_name}
          />
          <span>{aisle.name}</span>
          <span className="aisle-directory-count">{products.length}</span>
        </button>
      ))}
    </nav>
  )
}

interface AisleSectionProps extends AisleProducts {
  limit: number
  onShowAll: () => void
}

function AisleSection({ aisle, products, cents, limit, onShowAll }: AisleSectionProps) {
  const { data: changes } = usePriceChanges(ALL_TIME.period)
  const titleId = `pasillo-${aisle.key}`
  return (
    <section className="aisle" style={getAisleStyle(aisle)} aria-labelledby={titleId}>
      <div className="aisle-sign">
        <h2 id={titleId}>{aisle.name}</h2>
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
  const unit = product.prices.at(-1)?.unit
  const change = changes.find((item) => item.product_id === product.id && item.unit === unit)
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

function groupByAisle(
  products: Product[],
  getCategoryKey: (categoryId: number | null) => string | null,
): AisleProducts[] {
  const groups = Map.groupBy(products, ({ category_id }) => getAisle(getCategoryKey(category_id)))
  return [...groups]
    .map(([aisle, members]) => ({
      aisle,
      products: members,
      cents: members.reduce((sum, product) => sum + product.spent_cents, 0),
    }))
    .sort((a, b) => b.cents - a.cents)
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

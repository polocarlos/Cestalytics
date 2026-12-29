import { useContext } from 'react'
import { Link, useSearchParams } from 'react-router'
import {
  useCatalog,
  useCategories,
  useCategoryKeys,
  usePriceChanges,
  useProducts,
} from '../api/queries'
import type { Category, Product } from '../api/types'
import { getAisle } from '../aisles'
import { AisleDirectory, PlaceSelect } from '../components/AisleDirectory'
import { AisleSection } from '../components/AisleSection'
import { EmptyState } from '../components/EmptyState'
import { LocalOnly } from '../components/LocalOnly'
import { PageHeader } from '../components/PageHeader'
import { QueryState } from '../components/QueryState'
import { SupermarketFilter } from '../components/SupermarketFilter'
import { SupermarketContext } from '../supermarket'
import { ALL_TIME } from '../period'
import {
  findChange,
  groupByAisle,
  matchesCategory,
  matchesPrice,
  matchesSearch,
  type Place,
  type PriceFilter,
} from '../productFilters'

/** Productos de cada pasillo cuando se ven todos a la vez. */
const PRODUCTS_PER_AISLE = 8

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
  const { chain } = useContext(SupermarketContext)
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
      (chain === '' || product.chain === chain) &&
      matchesSearch(product, search) &&
      matchesPrice(findChange(product, changes), priceFilter),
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
            <SupermarketFilter />
            <PlaceSelect
              aisles={allAisles}
              value={categoryFilter ? `categoria:${categoryFilter}` : `pasillo:${aisleFilter}`}
              onChoose={choosePlace}
            />
            <LocalOnly>
              <CatalogLink />
            </LocalOnly>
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

/** Acceso al catálogo, con lo que falta por confirmar. */
function CatalogLink() {
  const { chain, present } = useContext(SupermarketContext)
  const { data: catalog } = useCatalog()
  // Solo se ofrece si se está viendo un supermercado que lo tenga.
  const hasCatalog = present.some(
    (supermarket) => supermarket.has_catalog && (chain === '' || supermarket.key === chain),
  )
  if (!hasCatalog) return null
  const pendingCount = catalog?.pending_count ?? 0
  return (
    <Link to="/catalogo" className="button-secondary">
      {pendingCount > 0 ? `Catálogo: ${pendingCount} por confirmar` : 'Catálogo de Mercadona'}
    </Link>
  )
}

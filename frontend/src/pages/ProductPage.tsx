import { useContext, useState } from 'react'
import { Link, useParams } from 'react-router'
import {
  useCategories,
  useCategoryKeys,
  useMergeProduct,
  useProductPrices,
  useProducts,
  useUnmergeProduct,
  useUpdateProduct,
} from '../api/queries'
import type { PricePoint, Product, ProductPrices } from '../api/types'
import { ActionError } from '../components/ActionError'
import { CatalogPanel } from '../components/CatalogPanel'
import { LocalOnly } from '../components/LocalOnly'
import { PageHeader } from '../components/PageHeader'
import { PriceHistoryChart } from '../components/PriceHistoryChart'
import { PriceTag } from '../components/PriceTag'
import { ProductIcon } from '../components/ProductIcon'
import { QueryState } from '../components/QueryState'
import { SupermarketName } from '../components/SupermarketFilter'
import { SupermarketContext } from '../supermarket'
import { formatDate, formatMoney, formatShare, formatUnit } from '../format'

const MIN_DATES_FOR_CHART = 3

export function ProductPage() {
  const productId = Number(useParams().productId)
  const products = useProducts()

  return (
    <QueryState query={products}>
      {(data) => {
        const product = data.find(({ id }) => id === productId)
        return product ? (
          // La clave reinicia los formularios al pasar de un producto a otro.
          <ProductDetail key={product.id} product={product} allProducts={data} />
        ) : (
          <PageHeader
            name="Producto"
            title="Este producto no existe"
            lead={
              <>
                Puede que lo hayas unido a otro o que hayas borrado sus tickets.{' '}
                <Link to="/productos">Ver todos los productos</Link>
              </>
            }
          />
        )
      }}
    </QueryState>
  )
}

function ProductDetail({ product, allProducts }: { product: Product; allProducts: Product[] }) {
  const prices = useProductPrices(product.id)
  const { present } = useContext(SupermarketContext)
  const hasCatalog = present.some(({ key, has_catalog }) => key === product.chain && has_catalog)

  return (
    <>
      <PageHeader
        name={product.display_name}
        lead={
          <>
            <SupermarketName chain={product.chain} />
            {formatMoney(product.spent_cents)} en{' '}
            {product.receipt_count === 1 ? '1 ticket' : `${product.receipt_count} tickets`}
          </>
        }
      />
      <QueryState query={prices}>
        {(data) => <PriceSection product={product} prices={data} />}
      </QueryState>
      <LocalOnly>
        {hasCatalog && <CatalogPanel product={product} />}
        <Corrections product={product} allProducts={allProducts} />
      </LocalOnly>
    </>
  )
}

function PriceSection({ product, prices }: { product: Product; prices: ProductPrices }) {
  const getCategoryKey = useCategoryKeys()
  const groups = groupComparable(prices.points)
  const hasFormats = groups.some((points) =>
    groups.some((other) => other !== points && other[0]?.unit === points[0]?.unit),
  )
  const sections = groups.map((points, index) => {
    const latest = points.at(-1)
    if (!latest) return null
    const { unit } = latest

    // Lo pesado en caja tiene precio por kilo, así que nunca es una bandeja variable.
    // La estimación solo usa el formato de la última compra, que es el primer grupo.
    const isVariable =
      prices.variable_weight &&
      unit === 'unit' &&
      groups.findIndex((group) => group[0]?.unit === 'unit') === index
    const typicalPrice = isVariable ? prices.typical_price : null
    const dates = new Set(points.map((point) => point.purchased_at.slice(0, 10)))

    return (
      <div key={`${unit}-${latest.format}`} className="price-section">
        <div className="price-section-tag">
          <ProductIcon
            categoryKey={getCategoryKey(product.category_id)}
            productName={product.display_name}
          />
          <PriceTag
            name={product.display_name}
            cents={typicalPrice?.median_cents ?? latest.price_cents}
            detail={isVariable ? 'por bandeja' : formatUnit(unit)}
          >
            {typicalPrice
              ? `Importe estimado. Normalmente, entre ${formatMoney(typicalPrice.low_cents)} y ${formatMoney(typicalPrice.high_cents)}`
              : `Última compra: ${formatDate(latest.purchased_at)}`}
          </PriceTag>
        </div>
        <div className="price-section-history">
          {dates.size >= MIN_DATES_FOR_CHART ? (
            <PriceHistoryChart
              points={points}
              unit={unit}
              isVariable={isVariable}
              typicalPrice={typicalPrice}
            />
          ) : (
            <ShortHistory points={points} />
          )}
          {isVariable && <VariableWeightNote prices={prices} />}
        </div>
      </div>
    )
  })
  return (
    <>
      {hasFormats && (
        <p className="notice">
          Este nombre aparece con precios muy distintos. Parecen formatos diferentes, como una
          unidad y un paquete, así que se muestran por separado.
        </p>
      )}
      {sections}
    </>
  )
}

/** Separa los precios por unidad y formato. Primero, lo comprado más recientemente. */
function groupComparable(points: PricePoint[]): PricePoint[][] {
  const groups = Map.groupBy(points, ({ unit, format }) => `${unit}-${format}`)
  const lastPurchase = (group: PricePoint[]) => group.at(-1)?.purchased_at ?? ''
  return [...groups.values()].sort((a, b) => lastPurchase(b).localeCompare(lastPurchase(a)))
}

function ShortHistory({ points }: { points: ProductPrices['points'] }) {
  return (
    <section className="panel">
      <h2>Precios pagados</h2>
      <ul className="plain-list">
        {points.map((point, index) => (
          <li key={index}>
            {formatDate(point.purchased_at)}: {formatMoney(point.price_cents)}
          </li>
        ))}
      </ul>
      <p className="muted">La gráfica aparece a partir de tres fechas de compra.</p>
    </section>
  )
}

function VariableWeightNote({ prices }: { prices: ProductPrices }) {
  const change = prices.price_change
  return (
    <>
      <p>{describeChange(change)}</p>
      <p className="muted">
        El ticket no indica el peso de la bandeja. Se supone que todas pesan parecido: si pasan a
        ser más grandes, parecerá que sube el precio.
      </p>
    </>
  )
}

function describeChange(change: ProductPrices['price_change']): string {
  if (change === null) return 'Hacen falta 10 compras para saber si el precio ha cambiado.'
  const groups = `tus últimas ${change.group_size} compras con las ${change.group_size} anteriores`
  if (!change.is_significant) return `Sin cambio claro de precio, al comparar ${groups}.`
  const verb = change.percent > 0 ? 'subido' : 'bajado'
  const amount = formatShare(Math.abs(change.percent) / 100)
  return `El importe ha ${verb} cerca de un ${amount}, al comparar ${groups}.`
}

function Corrections({ product, allProducts }: { product: Product; allProducts: Product[] }) {
  const categories = useCategories()
  const updateProduct = useUpdateProduct(product.id)

  return (
    <section className="panel">
      <h2>Corregir este producto</h2>
      <div className="form-stack">
        <label>
          Categoría
          <select
            value={product.category_id ?? ''}
            disabled={updateProduct.isPending}
            onChange={(event) => updateProduct.mutate({ category_id: Number(event.target.value) })}
          >
            {product.category_id === null && <option value="">Sin clasificar</option>}
            {categories.data?.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
        {product.category_source === 'manual' && (
          <button
            type="button"
            className="link-button"
            onClick={() => updateProduct.mutate({ category_id: null })}
          >
            Volver a la categoría automática
          </button>
        )}
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={product.variable_weight}
            disabled={updateProduct.isPending}
            onChange={(event) => updateProduct.mutate({ variable_weight: event.target.checked })}
          />
          Es una bandeja de peso variable
        </label>
        <ActionError error={updateProduct.error} />
      </div>
      <MergedNames product={product} />
      <MergeForm product={product} allProducts={allProducts} />
    </section>
  )
}

function MergedNames({ product }: { product: Product }) {
  const unmerge = useUnmergeProduct(product.id)
  if (product.raw_names.length === 1) {
    return (
      <p>
        En el ticket aparece como <span className="raw-name">{product.raw_names[0]}</span>.
      </p>
    )
  }
  return (
    <>
      <h3>Nombres unidos</h3>
      <ul className="plain-list">
        {product.raw_names.map((rawName) => (
          <li key={rawName}>
            <span className="raw-name">{rawName}</span>{' '}
            <button
              type="button"
              className="link-button"
              aria-label={`Separar ${rawName}`}
              disabled={unmerge.isPending}
              onClick={() => unmerge.mutate(rawName)}
            >
              Separar
            </button>
          </li>
        ))}
      </ul>
      <ActionError error={unmerge.error} />
    </>
  )
}

function MergeForm({ product, allProducts }: { product: Product; allProducts: Product[] }) {
  const merge = useMergeProduct(product.id)
  const [sourceId, setSourceId] = useState('')
  const candidates = allProducts
    .filter(({ id, chain }) => id !== product.id && chain === product.chain)
    .sort((a, b) => a.display_name.localeCompare(b.display_name, 'es'))

  if (candidates.length === 0) return null
  return (
    <details>
      <summary>Unir con otro producto</summary>
      <form
        className="form-stack"
        onSubmit={(event) => {
          event.preventDefault()
          merge.mutate(Number(sourceId), { onSuccess: () => setSourceId('') })
        }}
      >
        <p>Úsalo si el mismo producto aparece con dos nombres. Podrás separarlos después.</p>
        <label>
          Producto que se une a «{product.display_name}»
          <select required value={sourceId} onChange={(event) => setSourceId(event.target.value)}>
            <option value="">Elige un producto</option>
            {candidates.map((candidate) => (
              <option key={candidate.id} value={candidate.id}>
                {candidate.display_name}
              </option>
            ))}
          </select>
        </label>
        <button className="button-secondary" disabled={merge.isPending}>
          Unir productos
        </button>
        <ActionError error={merge.error} />
      </form>
    </details>
  )
}

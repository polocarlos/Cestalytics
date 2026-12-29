import { Link } from 'react-router'
import { useCategoryKeys, usePriceChanges } from '../api/queries'
import type { Product, ProductPriceChange } from '../api/types'
import { getAisleStyle } from '../aisles'
import { formatDate, formatMoney, formatShare } from '../format'
import { ALL_TIME } from '../period'
import { type AisleProducts, findChange } from '../productFilters'
import { ProductIcon } from './ProductIcon'
import { Sparkline } from './Sparkline'
import { SupermarketName } from './SupermarketFilter'

interface AisleSectionProps extends AisleProducts {
  /** Si se ha elegido una categoría, el rótulo la añade al pasillo. */
  categoryName: string | undefined
  limit: number
  onShowAll: () => void
}

/** Rótulo del pasillo y tabla con sus productos. */
export function AisleSection(props: AisleSectionProps) {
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
              <SupermarketName chain={product.chain} />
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

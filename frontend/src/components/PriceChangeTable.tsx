import { Link } from 'react-router'
import { useCategoryKeys, useProducts } from '../api/queries'
import type { Product, ProductPriceChange } from '../api/types'
import { formatChange, formatMoney } from '../format'
import { useSupermarketNames } from '../supermarket'
import { ProductIcon } from './ProductIcon'
import { Sparkline } from './Sparkline'

interface PriceChangeTableProps {
  title: string
  changes: ProductPriceChange[]
}

/** Productos con su precio anterior, su evolución y su precio actual. */
export function PriceChangeTable({ title, changes }: PriceChangeTableProps) {
  const { data: products } = useProducts()
  const byId = new Map(products?.map((product) => [product.id, product]))

  return (
    <section className="panel">
      <h2>{title}</h2>
      {changes.length === 0 ? (
        <p className="muted">Ningún producto en este periodo.</p>
      ) : (
        <table className="compact-table">
          <thead className="visually-hidden">
            <tr>
              <th scope="col">Producto</th>
              <th scope="col">Evolución</th>
              <th scope="col">Precio</th>
              <th scope="col">Cambio</th>
            </tr>
          </thead>
          <tbody>
            {changes.map((change) => (
              <ChangeRow
                key={`${change.product_id}-${change.unit}`}
                change={change}
                product={byId.get(change.product_id)}
              />
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

interface ChangeRowProps {
  change: ProductPriceChange
  product: Product | undefined
}

function ChangeRow({ change, product }: ChangeRowProps) {
  const getCategoryKey = useCategoryKeys()
  const prices = product?.prices ?? []
  const getSupermarketName = useSupermarketNames()
  const suffix = change.unit === 'kg' ? ' el kilo' : ''
  const previousPrice =
    change.first_price_cents === null
      ? 'Estimado: su peso varía'
      : `Antes ${formatMoney(change.first_price_cents)}${suffix}`
  return (
    <tr>
      <td>
        <div className="with-icon">
          <ProductIcon
            categoryKey={getCategoryKey(product?.category_id ?? null)}
            productName={change.display_name}
          />
          <div>
            <Link to={`/productos/${change.product_id}`}>{change.display_name}</Link>
            <span className="row-detail">
              {[previousPrice, getSupermarketName(product?.chain)].filter(Boolean).join(', ')}
            </span>
          </div>
        </div>
      </td>
      <td className="optional-column">
        <Sparkline prices={prices} isVariable={change.first_price_cents === null} />
      </td>
      <td className="number">
        {change.last_price_cents !== null && formatMoney(change.last_price_cents)}
      </td>
      <td className={`number ${change.percent > 0 ? 'price-up' : 'price-down'}`}>
        {formatChange(change.percent)}
      </td>
    </tr>
  )
}

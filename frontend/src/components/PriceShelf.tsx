import { Link } from 'react-router'
import { useCategoryKeys, useProducts } from '../api/queries'
import type { ProductPriceChange } from '../api/types'
import { formatDate, formatMoney, formatShare, formatUnit } from '../format'
import { PriceTag } from './PriceTag'
import { ProductIcon } from './ProductIcon'

interface PriceShelfProps {
  changes: ProductPriceChange[]
  /** Etiquetas amarillas, como las de las ofertas: solo para bajadas de precio. */
  isOffer?: boolean
}

/** Productos sobre un estante, cada uno con su etiqueta de precio debajo. */
export function PriceShelf({ changes, isOffer = false }: PriceShelfProps) {
  const { data: products } = useProducts()
  const getCategoryKey = useCategoryKeys()
  const findCategoryKey = (productId: number) =>
    getCategoryKey(products?.find(({ id }) => id === productId)?.category_id ?? null)

  return (
    <ul className={isOffer ? 'price-shelf price-shelf-offer' : 'price-shelf'}>
      {changes.map((change) => (
        <li key={`${change.product_id}-${change.unit}`}>
          <ShelfProduct
            categoryKey={findCategoryKey(change.product_id)}
            productName={change.display_name}
          />
          <PriceTag
            name={<Link to={`/productos/${change.product_id}`}>{change.display_name}</Link>}
            cents={change.last_price_cents}
            detail={formatUnit(change.unit)}
          >
            <PriceChangeNote change={change} />
          </PriceTag>
        </li>
      ))}
    </ul>
  )
}

interface ShelfProductProps {
  categoryKey: string | null
  productName: string
}

/** Dos unidades del producto, de pie sobre el borde azul del estante. */
export function ShelfProduct(props: ShelfProductProps) {
  return (
    <div className="shelf-product">
      <ProductIcon {...props} />
      <ProductIcon {...props} />
    </div>
  )
}

function PriceChangeNote({ change }: { change: ProductPriceChange }) {
  const amount = formatShare(Math.abs(change.percent) / 100)
  const verb = change.percent > 0 ? 'Sube' : 'Baja'
  return (
    <>
      <strong>
        <span aria-hidden="true">{change.percent > 0 ? '▲' : '▼'}</span> {verb} un {amount}
      </strong>
      <br />
      {change.first_price_cents === null
        ? 'Estimado: su peso varía'
        : `Antes ${formatMoney(change.first_price_cents)}, el ${formatDate(change.first_date)}`}
    </>
  )
}

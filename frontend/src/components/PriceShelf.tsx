import { Link } from 'react-router'
import type { ProductPriceChange } from '../api/types'
import { formatDate, formatMoney, formatShare, formatUnit } from '../format'
import { PriceTag } from './PriceTag'

/** Fila de etiquetas colgadas de un lineal, una por producto. */
export function PriceShelf({ changes }: { changes: ProductPriceChange[] }) {
  return (
    <ul className="price-shelf">
      {changes.map((change) => (
        <li key={`${change.product_id}-${change.unit}`}>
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

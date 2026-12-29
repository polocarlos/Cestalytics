import type { CatalogProduct } from '../api/types'
import { describeReferencePrice, describeSize } from '../catalog'
import { formatMoney } from '../format'

interface CatalogOptionsProps {
  options: CatalogProduct[]
  /** Nombre del producto del ticket, para quien usa lector de pantalla. */
  productName: string
  isPending: boolean
  onChoose: (catalogId: string) => void
}

/** Productos del catálogo entre los que elegir la pareja. */
export function CatalogOptions(props: CatalogOptionsProps) {
  const { options, productName, isPending, onChoose } = props
  return (
    <ul className="catalog-options">
      {options.map((option) => (
        <li key={option.id}>
          <div>
            <strong>{option.name}</strong>
            <span className="row-detail">
              {[describeSize(option), describeReferencePrice(option)].filter(Boolean).join(', ')}
            </span>
          </div>
          <span className="number">
            {option.is_approximate && '≈ '}
            {formatMoney(option.price_cents)}
          </span>
          <button
            type="button"
            className="button-secondary"
            aria-label={`${productName} es ${option.name}, ${formatMoney(option.price_cents)}`}
            disabled={isPending}
            onClick={() => onChoose(option.id)}
          >
            Es este
          </button>
        </li>
      ))}
    </ul>
  )
}

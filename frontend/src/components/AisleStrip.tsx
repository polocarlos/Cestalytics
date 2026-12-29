import { Link } from 'react-router'
import { useCategoryKeys } from '../api/queries'
import type { CategorySpending } from '../api/types'
import { type AisleSpending, getAisleStyle, sumByAisle } from '../aisles'
import { formatMoney, formatShare } from '../format'

/** Por debajo de esta parte del total, en el bloque solo cabe el nombre en vertical. */
const NARROW_SHARE = 0.065

/** Reparto del gasto: cada bloque ocupa lo que pesa su pasillo. */
export function AisleStrip({ categories }: { categories: CategorySpending[] }) {
  const getCategoryKey = useCategoryKeys()
  const aisles = sumByAisle(
    categories.map((category) => ({
      categoryKey: getCategoryKey(category.category_id),
      cents: category.spent_cents,
    })),
  )
  const total = aisles.reduce((sum, { cents }) => sum + cents, 0)

  return (
    <ul className="aisle-strip">
      {aisles.map(({ aisle, cents }) => {
        const share = cents / total
        return (
          <li
            key={aisle.key}
            className={share < NARROW_SHARE ? 'aisle-strip-narrow' : undefined}
            style={{ ...getAisleStyle(aisle), flexGrow: cents }}
          >
            <Link
              to={`/productos?pasillo=${aisle.key}`}
              title={`${aisle.name}: ${formatMoney(cents)}`}
            >
              <span>{aisle.name}</span>
              <strong>{formatShare(share)}</strong>
            </Link>
          </li>
        )
      })}
    </ul>
  )
}

/** Franja fina, sin texto. Quien la usa debe dar también las cifras. */
export function AisleMix({ aisles }: { aisles: AisleSpending[] }) {
  return (
    <span className="aisle-mix" aria-hidden="true">
      {aisles.map(({ aisle, cents }) => (
        <span
          key={aisle.key}
          title={`${aisle.name}: ${formatMoney(cents)}`}
          style={{ ...getAisleStyle(aisle), flexGrow: cents }}
        />
      ))}
    </span>
  )
}

/** Lista de pasillos con su color y su importe. */
export function AisleLegend({ aisles }: { aisles: AisleSpending[] }) {
  return (
    <ul className="aisle-legend">
      {aisles.map(({ aisle, cents }) => (
        <li key={aisle.key} style={getAisleStyle(aisle)}>
          <span>{aisle.name}</span>
          <span className="number">{formatMoney(cents)}</span>
        </li>
      ))}
    </ul>
  )
}

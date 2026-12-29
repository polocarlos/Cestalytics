import { Link } from 'react-router'
import { useCategoryKeys } from '../api/queries'
import type { CategorySpending } from '../api/types'
import { type AisleSpending, getAisleStyle, sumByAisle } from '../aisles'
import { formatMoney, formatShare } from '../format'
import { ProductIcon } from './ProductIcon'

const VISIBLE_AISLES = 7

/** Los pasillos en los que más se gasta. */
export function AisleBars({ categories }: { categories: CategorySpending[] }) {
  const getCategoryKey = useCategoryKeys()
  const aisles = sumByAisle(
    categories.map((category) => ({
      categoryKey: getCategoryKey(category.category_id),
      cents: category.spent_cents,
    })),
  )
  const total = aisles.reduce((sum, { cents }) => sum + cents, 0)
  const largest = aisles[0]?.cents ?? 1

  return (
    <table className="compact-table">
      <thead className="visually-hidden">
        <tr>
          <th scope="col">Pasillo</th>
          <th scope="col">Comparación</th>
          <th scope="col">Parte del gasto</th>
        </tr>
      </thead>
      <tbody>
        {aisles.slice(0, VISIBLE_AISLES).map(({ aisle, cents }) => (
          <tr key={aisle.key}>
            <td>
              <div className="with-icon">
                <ProductIcon categoryKey={aisle.categoryKeys[0] ?? null} />
                <Link to={`/productos?pasillo=${aisle.key}`}>{aisle.name}</Link>
              </div>
            </td>
            <td className="bar-cell">
              <div className="bar" style={{ width: `${(100 * cents) / largest}%` }} />
            </td>
            <td className="number">{formatShare(cents / total)}</td>
          </tr>
        ))}
      </tbody>
    </table>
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

import { Link } from 'react-router'
import { useCategoryKeys } from '../api/queries'
import type { CategorySpending } from '../api/types'
import { getAisle, getAisleStyle } from '../aisles'
import { formatMoney, formatShare } from '../format'
import { ProductIcon } from './ProductIcon'

/** Ranking de categorías. Es una tabla con barras, así que no necesita otra vista. */
export function CategoryBars({ categories }: { categories: CategorySpending[] }) {
  const getCategoryKey = useCategoryKeys()
  const total = categories.reduce((sum, category) => sum + category.spent_cents, 0)
  const largest = Math.max(...categories.map((category) => category.spent_cents), 1)

  return (
    <table className="category-bars">
      <thead className="visually-hidden">
        <tr>
          <th scope="col">Categoría</th>
          <th scope="col">Comparación</th>
          <th scope="col">Gasto</th>
          <th scope="col">Porcentaje</th>
        </tr>
      </thead>
      <tbody>
        {categories.map((category) => (
          <tr
            key={category.category_id ?? 'none'}
            style={getAisleStyle(getAisle(getCategoryKey(category.category_id)))}
          >
            <th scope="row" className="with-icon">
              <ProductIcon categoryKey={getCategoryKey(category.category_id)} />
              <Link to={`/productos?categoria=${category.category_id ?? 'ninguna'}`}>
                {category.name}
              </Link>
            </th>
            <td className="category-bar-cell">
              <div
                className="category-bar"
                style={{ width: `${Math.max(0, (100 * category.spent_cents) / largest)}%` }}
              />
            </td>
            <td className="number">{formatMoney(category.spent_cents)}</td>
            <td className="number muted">
              {total > 0 ? formatShare(category.spent_cents / total) : ''}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

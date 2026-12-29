import { Link } from 'react-router'
import { useCategories, useUpdateCategory } from '../api/queries'
import type { Essentials } from '../api/types'
import { formatMoney, formatShare } from '../format'
import { ActionError } from './ActionError'
import { LocalOnly } from './LocalOnly'

/** Porcentaje de primera necesidad y el criterio con el que se calcula. */
export function EssentialsPanel({ essentials }: { essentials: Essentials }) {
  if (essentials.spent_cents <= 0) return null
  const share = essentials.essential_cents / essentials.spent_cents

  return (
    <section className="panel" aria-labelledby="essentials-title">
      <h2 id="essentials-title">Primera necesidad</h2>
      <p className="lead">
        El {formatShare(share)} del gasto, {formatMoney(essentials.essential_cents)}, fue en
        productos básicos.
      </p>
      <div className="meter" aria-hidden="true">
        <div style={{ width: `${Math.min(100, Math.max(0, share * 100))}%` }} />
      </div>
      {essentials.unclassified_cents > 0 && (
        <p className="muted">
          Quedan {formatMoney(essentials.unclassified_cents)} en productos{' '}
          <Link to="/productos?categoria=ninguna">sin clasificar</Link>, que no cuentan como
          básicos.
        </p>
      )}
      <LocalOnly>
        <details>
          <summary>Elegir qué es básico</summary>
          <EssentialCategories />
        </details>
      </LocalOnly>
    </section>
  )
}

function EssentialCategories() {
  const categories = useCategories()
  const updateCategory = useUpdateCategory()

  return (
    <fieldset className="checkbox-grid">
      <legend>No hay una definición oficial. Marca las categorías que lo son para ti.</legend>
      {categories.data?.map((category) => (
        <label key={category.id}>
          <input
            type="checkbox"
            checked={category.is_essential}
            disabled={updateCategory.isPending}
            onChange={(event) =>
              updateCategory.mutate({ id: category.id, isEssential: event.target.checked })
            }
          />
          {category.name}
        </label>
      ))}
      <ActionError error={updateCategory.error} />
    </fieldset>
  )
}

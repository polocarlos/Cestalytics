import { Fragment } from 'react'
import type { AisleProducts, Place } from '../productFilters'
import { ProductIcon } from './ProductIcon'

interface AisleDirectoryProps {
  aisles: AisleProducts[]
  selectedAisle: string
  selectedCategory: string
  onChoose: (place: Place) => void
}

/** Pasillos y, dentro del elegido, sus categorías. */
export function AisleDirectory(props: AisleDirectoryProps) {
  const { aisles, selectedAisle, selectedCategory, onChoose } = props
  return (
    <nav className="aisle-directory" aria-label="Pasillos y categorías">
      <button
        type="button"
        aria-pressed={selectedAisle === '' && selectedCategory === ''}
        onClick={() => onChoose({ kind: 'todo' })}
      >
        Todos los pasillos
      </button>
      <ul>
        {aisles.map(({ aisle, products, categories }) => {
          const hasSelectedCategory = categories.some(({ filter }) => filter === selectedCategory)
          const isOpen = selectedAisle === aisle.key || hasSelectedCategory
          // Con una sola categoría, el segundo nivel repetiría el primero.
          const hasLevels = categories.length > 1
          return (
            <li key={aisle.key}>
              <button
                type="button"
                aria-pressed={selectedAisle === aisle.key}
                aria-expanded={hasLevels ? isOpen : undefined}
                onClick={() => onChoose({ kind: 'pasillo', value: aisle.key })}
              >
                <ProductIcon categoryKey={aisle.categoryKeys[0] ?? null} />
                <span>{aisle.name}</span>
                <span className="aisle-directory-count">{products.length}</span>
              </button>
              {isOpen && hasLevels && (
                <ul className="aisle-directory-categories">
                  {categories.map(({ filter, name, count }) => (
                    <li key={filter}>
                      <button
                        type="button"
                        aria-pressed={selectedCategory === filter}
                        onClick={() => onChoose({ kind: 'categoria', value: filter })}
                      >
                        <span>{name}</span>
                        <span className="aisle-directory-count">{count}</span>
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </li>
          )
        })}
      </ul>
    </nav>
  )
}

interface PlaceSelectProps {
  aisles: AisleProducts[]
  value: string
  onChoose: (place: Place) => void
}

/** El mismo directorio en un desplegable, para pantallas estrechas. */
export function PlaceSelect({ aisles, value, onChoose }: PlaceSelectProps) {
  return (
    <label className="place-select">
      Pasillo o categoría
      <select
        value={value}
        onChange={(event) => {
          const [kind, chosen = ''] = event.target.value.split(':')
          if (chosen === '') onChoose({ kind: 'todo' })
          else onChoose({ kind: kind === 'categoria' ? 'categoria' : 'pasillo', value: chosen })
        }}
      >
        <option value="pasillo:">Todos los pasillos</option>
        {aisles.map(({ aisle, products, categories }) => (
          <Fragment key={aisle.key}>
            <option value={`pasillo:${aisle.key}`} className="aisle-option">
              {aisle.name} ({products.length})
            </option>
            {categories.length > 1 &&
              categories.map(({ filter, name, count }) => (
                // Los espacios marcan el segundo nivel en las listas del sistema.
                <option key={filter} value={`categoria:${filter}`}>
                  {'\u00a0\u00a0\u00a0'}
                  {name} ({count})
                </option>
              ))}
          </Fragment>
        ))}
      </select>
    </label>
  )
}

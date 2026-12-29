import { useContext } from 'react'
import { SupermarketContext, useSupermarketNames } from '../supermarket'

/** Desplegable para ver un solo supermercado. Con uno solo no aparece. */
export function SupermarketFilter() {
  const { chain, setChain, present } = useContext(SupermarketContext)
  if (present.length < 2) return null
  return (
    <label>
      Supermercado
      <select value={chain} onChange={(event) => setChain(event.target.value)}>
        <option value="">Todos</option>
        {present.map(({ key, name }) => (
          <option key={key} value={key}>
            {name}
          </option>
        ))}
      </select>
    </label>
  )
}

/** Nombre del supermercado seguido de una coma, si hace falta distinguirlo. */
export function SupermarketName({ chain }: { chain: string }) {
  const getSupermarketName = useSupermarketNames()
  const name = getSupermarketName(chain)
  return name ? `${name}, ` : null
}

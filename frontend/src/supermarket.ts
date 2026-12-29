import { createContext, useContext } from 'react'
import type { Store, Supermarket } from './api/types'

interface SupermarketContextValue {
  /** Clave del supermercado elegido, o vacío para verlos todos. */
  chain: string
  setChain: (chain: string) => void
  /** Supermercados de los que hay tickets. */
  present: Supermarket[]
}

/** El supermercado elegido se comparte, igual que el periodo, entre todas las pantallas. */
export const SupermarketContext = createContext<SupermarketContextValue>({
  chain: '',
  setChain: () => undefined,
  present: [],
})

/**
 * Devuelve una función que da el nombre de un supermercado. Lo deja vacío si solo se
 * está viendo uno, porque entonces no hay nada que distinguir.
 */
export function useSupermarketNames() {
  const { chain: chosen, present } = useContext(SupermarketContext)
  const isNeeded = chosen === '' && present.length > 1
  return (chain: string | undefined) =>
    isNeeded ? (present.find(({ key }) => key === chain)?.name ?? '') : ''
}

/** Dirección de la tienda, o su nombre corto si el ticket no la trae. */
export function getStoreName(store: Store): string {
  return store.address || store.name || store.chain
}

/** Dirección completa: «C/ Inventada, 12, 46999 Villaejemplo». */
export function getStoreAddress(store: Store): string {
  const town = `${store.postal_code} ${store.city}`.trim()
  return [getStoreName(store), town].filter(Boolean).join(', ')
}

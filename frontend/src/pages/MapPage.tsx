import { useCallback, useState } from 'react'
import { useGeocodeStore, usePlaceStore, useStores } from '../api/queries'
import type { StoreActivity } from '../api/types'
import { ActionError } from '../components/ActionError'
import { EmptyState } from '../components/EmptyState'
import { LocalOnly } from '../components/LocalOnly'
import { PageHeader } from '../components/PageHeader'
import { PeriodFilter } from '../components/PeriodFilter'
import { QueryState } from '../components/QueryState'
import { SupermarketName } from '../components/SupermarketFilter'
import { getStoreAddress, getStoreName } from '../supermarket'
import { type Position, StoreMap } from '../components/StoreMap'
import { formatMoney } from '../format'
import { ALL_TIME, usePeriod } from '../period'

export function MapPage() {
  const { selection } = usePeriod()
  const stores = useStores(selection.period)

  return (
    <QueryState query={stores}>
      {(data) =>
        data.length === 0 && selection.preset === ALL_TIME.preset ? (
          <EmptyState pageName="Mapa" />
        ) : (
          <StoresOnMap stores={data} />
        )
      }
    </QueryState>
  )
}

function StoresOnMap({ stores }: { stores: StoreActivity[] }) {
  const placeStore = usePlaceStore()
  const [storeIdToPlace, setStoreIdToPlace] = useState<number | null>(null)
  const [focusedStore, setFocusedStore] = useState<StoreActivity | null>(null)
  const storeToPlace = stores.find((store) => store.id === storeIdToPlace) ?? null
  const { mutate: savePosition } = placeStore

  const handlePlace = useCallback(
    (position: Position) => {
      if (storeIdToPlace === null) return
      savePosition(
        { storeId: storeIdToPlace, position },
        { onSuccess: () => setStoreIdToPlace(null) },
      )
    },
    [savePosition, storeIdToPlace],
  )

  return (
    <>
      <PageHeader name="Mapa" title="Dónde compras" controls={<PeriodFilter />} />
      <SearchPanel stores={stores} />
      {storeToPlace && (
        <div className="notice" role="status">
          <p>
            Haz clic en el mapa donde está <strong>{getStoreName(storeToPlace)}</strong>, o muévelo
            hasta allí y pulsa «Situar en el centro del mapa».
          </p>
          <button
            type="button"
            className="button-secondary"
            onClick={() => setStoreIdToPlace(null)}
          >
            Cancelar
          </button>
        </div>
      )}
      <ActionError error={placeStore.error} />
      <div className="map-columns">
        <StoreMap
          stores={stores}
          storeToPlace={storeToPlace}
          focusedStore={focusedStore}
          onPlace={handlePlace}
        />
        <StoreTable
          stores={stores}
          onChoose={setStoreIdToPlace}
          // Una copia nueva permite volver a la misma tienda tras mover el mapa.
          onFocus={(store) => setFocusedStore({ ...store })}
        />
      </div>
    </>
  )
}

/** Busca las tiendas sin situar, solo cuando el usuario lo pide. */
function SearchPanel({ stores }: { stores: StoreActivity[] }) {
  const geocodeStore = useGeocodeStore()
  const [pendingCount, setPendingCount] = useState(0)
  const [failedCount, setFailedCount] = useState(0)
  // Sin dirección no hay nada que buscar: esas tiendas se sitúan a mano.
  const unlocated = stores.filter((store) => store.lat === null && store.address !== '')
  const withoutAddress = stores.filter((store) => store.lat === null && store.address === '')

  const searchAll = async () => {
    setFailedCount(0)
    for (const [index, store] of unlocated.entries()) {
      setPendingCount(unlocated.length - index)
      try {
        await geocodeStore.mutateAsync(store.id)
      } catch {
        // Se sigue con las demás. «geocodeStore.error» conserva el último motivo.
        setFailedCount((count) => count + 1)
      }
    }
    setPendingCount(0)
  }

  if (pendingCount > 0) {
    return <p role="status">Buscando tiendas. Quedan {pendingCount}.</p>
  }
  if (unlocated.length === 0) {
    return withoutAddress.length > 0 ? (
      <p className="notice">
        Los tickets de algunas tiendas no traen su dirección. Pulsa «Situar a mano» en la lista para
        verlas en el mapa.
      </p>
    ) : null
  }
  return (
    <div className="notice">
      <p>
        {unlocated.length === 1
          ? 'Falta 1 tienda por situar.'
          : `Faltan ${unlocated.length} tiendas por situar.`}{' '}
        Para buscarlas se envían su dirección y el nombre del supermercado a Nominatim, el buscador
        de OpenStreetMap. El resultado se guarda y no se vuelve a pedir.
      </p>
      <button type="button" className="button" onClick={() => void searchAll()}>
        Buscar tiendas
      </button>
      {failedCount > 0 && <ActionError error={geocodeStore.error} />}
    </div>
  )
}

interface StoreTableProps {
  stores: StoreActivity[]
  onChoose: (storeId: number) => void
  onFocus: (store: StoreActivity) => void
}

function StoreTable({ stores, onChoose, onFocus }: StoreTableProps) {
  if (stores.length === 0) return <p>No hay tickets en este periodo.</p>
  return (
    <section className="panel">
      <h2>Compras por tienda</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Tienda</th>
            <th scope="col" className="number">
              Compras
            </th>
            <th scope="col" className="number">
              Gasto
            </th>
          </tr>
        </thead>
        <tbody>
          {stores.map((store) => (
            <tr key={store.id}>
              <td>
                <SupermarketName chain={store.chain} />
                {getStoreAddress(store)}
                <div className="store-actions">
                  {store.lat !== null && (
                    <button
                      type="button"
                      className="link-button"
                      aria-label={`Ver en el mapa: ${getStoreName(store)}`}
                      onClick={() => onFocus(store)}
                    >
                      Ver en el mapa
                    </button>
                  )}
                  {store.location_source === 'approximate' && (
                    <span className="muted">Posición aproximada</span>
                  )}
                  <LocalOnly>
                    <button
                      type="button"
                      className="link-button"
                      aria-label={`${store.lat === null ? 'Situar a mano' : 'Corregir posición'}: ${getStoreName(store)}`}
                      onClick={() => onChoose(store.id)}
                    >
                      {store.lat === null ? 'Situar a mano' : 'Corregir posición'}
                    </button>
                  </LocalOnly>
                </div>
              </td>
              <td className="number">{store.purchase_count}</td>
              <td className="number">{formatMoney(store.spent_cents)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

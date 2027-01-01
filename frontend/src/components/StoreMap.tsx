import L from 'leaflet'
import { useEffect, useRef, useState } from 'react'
import 'leaflet/dist/leaflet.css'
import type { StoreActivity } from '../api/types'
import { formatPurchases } from '../format'
import { getStoreName } from '../supermarket'

export interface Position {
  lat: number
  lon: number
}

const TILE_URL = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png'
// Los enlaces se abren aparte: el programa de Windows no tiene botón para volver.
const ATTRIBUTION =
  '© colaboradores de <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">OpenStreetMap</a>'
const LEAFLET_LINK = '<a href="https://leafletjs.com" target="_blank" rel="noreferrer">Leaflet</a>'
const SPAIN: L.LatLngTuple = [40, -3.7]
const USUAL_AREA_METERS = 25_000
const MIN_RADIUS = 9
const MAX_RADIUS = 28

interface StoreMapProps {
  stores: StoreActivity[]
  /** Tienda que se está situando a mano, si hay alguna. */
  storeToPlace: StoreActivity | null
  /** Tienda que se quiere ver de cerca, si hay alguna. */
  focusedStore: StoreActivity | null
  onPlace: (position: Position) => void
}

/**
 * Mapa de Leaflet. Se usa sin adaptador para React: Leaflet controla su propio
 * trozo de página, y los efectos le comunican los cambios.
 */
export function StoreMap({ stores, storeToPlace, focusedStore, onPlace }: StoreMapProps) {
  const containerRef = useRef<HTMLDivElement>(null)
  const [map, setMap] = useState<L.Map | null>(null)
  const [hasTileError, setHasTileError] = useState(false)

  useEffect(() => {
    if (!containerRef.current) return
    const animate = !window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const newMap = L.map(containerRef.current, {
      zoomAnimation: animate,
      fadeAnimation: animate,
    }).setView(SPAIN, 5)
    newMap.attributionControl.setPrefix(LEAFLET_LINK)
    L.tileLayer(TILE_URL, { maxZoom: 19, attribution: ATTRIBUTION })
      .on('tileerror', () => setHasTileError(true))
      .on('tileload', () => setHasTileError(false))
      .addTo(newMap)
    setMap(newMap)
    return () => {
      newMap.remove()
      setMap(null)
    }
  }, [])

  useEffect(() => {
    if (!map) return
    const layer = L.layerGroup(createCircles(stores)).addTo(map)
    return () => {
      layer.remove()
    }
  }, [map, stores])

  // Se encuadra de nuevo solo si cambia alguna posición, para no mover el mapa
  // mientras se consulta.
  const located = stores.filter(isLocated)
  const locatedKey = JSON.stringify(located.map(({ lat, lon }) => [lat, lon]))
  useEffect(() => {
    const points = JSON.parse(locatedKey) as L.LatLngTuple[]
    if (map) fitPoints(map, keepUsualArea(points))
  }, [map, locatedKey])

  useEffect(() => {
    if (!map || !focusedStore || !isLocated(focusedStore)) return
    map.setView([focusedStore.lat, focusedStore.lon], 16)
    map.getContainer().scrollIntoView({ block: 'nearest' })
  }, [map, focusedStore])

  const isPlacing = storeToPlace !== null
  useEffect(() => {
    if (!map || !isPlacing) return
    const place = (event: L.LeafletMouseEvent) =>
      onPlace({ lat: event.latlng.lat, lon: event.latlng.lng })
    map.on('click', place)
    return () => {
      map.off('click', place)
    }
  }, [map, isPlacing, onPlace])

  const placeInCenter = () => {
    const center = map?.getCenter()
    if (center) onPlace({ lat: center.lat, lon: center.lng })
  }

  return (
    <div className={isPlacing ? 'store-map store-map-placing' : 'store-map'}>
      <div ref={containerRef} className="map-canvas" role="region" aria-label="Mapa de tiendas" />
      {isPlacing && (
        <button type="button" className="button map-center-button" onClick={placeInCenter}>
          Situar en el centro del mapa
        </button>
      )}
      {map && !isPlacing && located.length > 1 && (
        <button
          type="button"
          className="link-button"
          onClick={() =>
            fitPoints(
              map,
              located.map(({ lat, lon }) => [lat, lon]),
            )
          }
        >
          Encuadrar todas las tiendas
        </button>
      )}
      {hasTileError && (
        <p className="error-text" role="status">
          No se ha podido cargar el fondo del mapa. Comprueba tu conexión. La lista de tiendas sigue
          disponible.
        </p>
      )}
    </div>
  )
}

type LocatedStore = StoreActivity & { lat: number; lon: number }

function isLocated(store: StoreActivity): store is LocatedStore {
  return store.lat !== null && store.lon !== null
}

/**
 * Deja solo las tiendas cercanas a la más visitada, que es la primera. Así, una
 * compra en otra ciudad no aleja el mapa hasta amontonar las demás.
 */
function keepUsualArea(points: L.LatLngTuple[]): L.LatLngTuple[] {
  const [mostVisited] = points
  if (!mostVisited) return []
  return points.filter((point) => L.latLng(point).distanceTo(mostVisited) < USUAL_AREA_METERS)
}

function fitPoints(map: L.Map, points: L.LatLngTuple[]) {
  if (points.length > 0) {
    map.fitBounds(L.latLngBounds(points), { padding: [40, 40], maxZoom: 15 })
  }
}

/** El área de cada círculo es proporcional al número de compras. */
function createCircles(stores: StoreActivity[]): L.CircleMarker[] {
  const mostPurchases = Math.max(...stores.map((store) => store.purchase_count), 1)
  const circles: L.CircleMarker[] = []
  for (const store of stores.filter(isLocated)) {
    const radius = MAX_RADIUS * Math.sqrt(store.purchase_count / mostPurchases)
    const circle = L.circleMarker([store.lat, store.lon], {
      radius: Math.max(MIN_RADIUS, radius),
      color: '#ffffff',
      weight: 2,
      fillColor: '#1b4f9c',
      fillOpacity: 0.8,
      // El clic debe llegar al mapa para poder situar una tienda cerca de otra.
      bubblingMouseEvents: true,
    })
    circle.bindTooltip(createTooltip(store))
    circles.push(circle)
  }
  return circles
}

function createTooltip(store: StoreActivity): HTMLElement {
  // Se crea con textContent para que la dirección nunca se interprete como HTML.
  const tooltip = document.createElement('div')
  const purchases = document.createElement('strong')
  purchases.textContent = formatPurchases(store.purchase_count)
  const address = document.createElement('div')
  address.textContent = getStoreName(store)
  tooltip.append(purchases, address)
  return tooltip
}

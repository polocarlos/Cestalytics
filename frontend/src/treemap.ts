/** Rectángulo en proporción al total: de 0 a 1 en cada eje. */
export interface Tile {
  left: number
  top: number
  width: number
  height: number
}

/**
 * Reparte el espacio en recuadros con un área proporcional a su importe y lo más
 * cuadrados posible (algoritmo «squarified treemap»).
 */
export function arrangeTiles(amounts: number[], aspectRatio: number): Tile[] {
  const total = sum(amounts)
  const pending = amounts
    .map((amount, index) => ({ index, area: (amount / total) * aspectRatio }))
    .sort((a, b) => b.area - a.area)
  const tiles: Tile[] = []
  // Espacio libre. Mide «aspectRatio» de ancho y 1 de alto.
  let [left, top, width, height] = [0, 0, aspectRatio, 1]

  while (pending.length > 0) {
    const isColumn = width >= height
    const side = isColumn ? height : width
    const strip = pending.splice(0, 1)
    while (pending[0]) {
      const areas = strip.map(({ area }) => area)
      if (getWorstRatio([...areas, pending[0].area], side) > getWorstRatio(areas, side)) break
      strip.push(...pending.splice(0, 1))
    }

    const thickness = sum(strip.map(({ area }) => area)) / side
    let position = 0
    for (const { index, area } of strip) {
      const length = area / thickness
      const tile = isColumn
        ? { left, top: top + position, width: thickness, height: length }
        : { left: left + position, top, width: length, height: thickness }
      tiles[index] = {
        ...tile,
        left: tile.left / aspectRatio,
        width: tile.width / aspectRatio,
      }
      position += length
    }
    if (isColumn) {
      left += thickness
      width -= thickness
    } else {
      top += thickness
      height -= thickness
    }
  }
  return tiles
}

/** Relación entre los lados del recuadro más alargado de una fila. */
function getWorstRatio(areas: number[], side: number): number {
  const thickness = sum(areas) / side
  return Math.max(
    ...areas.map((area) => {
      const length = area / thickness
      return Math.max(length / thickness, thickness / length)
    }),
  )
}

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0)

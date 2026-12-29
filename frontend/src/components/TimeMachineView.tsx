import {
  type CSSProperties,
  type ReactNode,
  useLayoutEffect,
  useMemo,
  useRef,
  useState,
} from 'react'
import { Link } from 'react-router'
import { useCategoryKeys } from '../api/queries'
import type { TimeMachine, TimeMachineLine } from '../api/types'
import { getAisle, getAisleStyle } from '../aisles'
import { formatMoney, formatMonth, formatShare } from '../format'
import { arrangeTiles, type Tile } from '../treemap'
import { ProductIcon } from './ProductIcon'

const WIDE_RATIO = 1.9
const NARROW_RATIO = 1.1
const NARROW_WIDTH = 480

interface TimeMachineViewProps {
  data: TimeMachine
  /** Lo que sirve para elegir la compra. */
  children: ReactNode
}

/** Una compra dividida en recuadros que crecen o encogen al cambiar de mes. */
export function TimeMachineView({ data, children }: TimeMachineViewProps) {
  const { months, lines, base_month: baseMonth } = data
  const [monthIndex, setMonthIndex] = useState(() => chooseFirstMonth(data))
  const month = months[monthIndex] ?? baseMonth
  const baseTotal = sum(lines.map((line) => line.amount_cents))
  const total = sum(lines.map((line) => getAmount(line, monthIndex)))
  const paid = sum(
    lines.map((line) =>
      line.amounts[monthIndex]?.source === 'paid' ? getAmount(line, monthIndex) : 0,
    ),
  )

  return (
    <div className="time-machine">
      <div className="time-machine-controls">
        {children}
        <label className="time-slider">
          <span>
            Ver los precios de <strong>{formatMonth(month)}</strong>
          </span>
          <input
            type="range"
            min={0}
            max={months.length - 1}
            value={monthIndex}
            aria-valuetext={formatMonth(month)}
            onChange={(event) => setMonthIndex(Number(event.target.value))}
          />
          <span className="time-slider-ends" aria-hidden="true">
            <span>{formatMonth(months[0] ?? baseMonth)}</span>
            <span>{formatMonth(months.at(-1) ?? baseMonth)}</span>
          </span>
        </label>
        <p className="time-machine-result" role="status">
          {describeTotal(total, baseTotal, month, baseMonth)}
        </p>
        <p className="muted">
          El área de cada recuadro es su precio. La línea fina marca el de {formatMonth(baseMonth)}.{' '}
          {paid < total && (
            <>
              El {formatShare(paid / total)} del importe usa precios que has pagado tú. El resto,
              marcado con «≈», se estima con el IPC.
            </>
          )}
        </p>
      </div>
      <TicketTiles data={data} monthIndex={monthIndex} />
      <details>
        <summary>Ver los precios uno a uno</summary>
        <AmountsTable data={data} monthIndex={monthIndex} />
      </details>
    </div>
  )
}

function TicketTiles({ data, monthIndex }: { data: TimeMachine; monthIndex: number }) {
  const { lines } = data
  const containerRef = useRef<HTMLDivElement>(null)
  const [aspectRatio, setAspectRatio] = useState(WIDE_RATIO)

  useLayoutEffect(() => {
    const container = containerRef.current
    if (!container) return
    const observer = new ResizeObserver(([entry]) => {
      if (!entry) return
      setAspectRatio(entry.contentRect.width < NARROW_WIDTH ? NARROW_RATIO : WIDE_RATIO)
    })
    observer.observe(container)
    return () => observer.disconnect()
  }, [])

  // Cada producto tiene un hueco fijo, del tamaño de su precio más alto. Así su
  // recuadro crece o encoge sin mover a los demás.
  const highestAmounts = useMemo(() => lines.map(getHighestAmount), [lines])
  const slots = useMemo(
    () => arrangeTiles(highestAmounts, aspectRatio),
    [highestAmounts, aspectRatio],
  )

  return (
    // Los mismos datos están en la tabla, que sí se puede leer con un lector de pantalla.
    <div ref={containerRef} className="ticket-tiles" style={{ aspectRatio }} aria-hidden="true">
      {lines.map((line, index) => {
        const slot = slots[index]
        return slot && <LineTile key={index} line={line} slot={slot} monthIndex={monthIndex} />
      })}
    </div>
  )
}

interface LineTileProps {
  line: TimeMachineLine
  slot: Tile
  monthIndex: number
}

function LineTile({ line, slot, monthIndex }: LineTileProps) {
  const getCategoryKey = useCategoryKeys()
  const categoryKey = getCategoryKey(line.category_id)
  const amount = getAmount(line, monthIndex)
  const change = describeChange(amount, line.amount_cents)
  const price = `${isEstimated(line, monthIndex) ? '≈ ' : ''}${formatMoney(amount)}`
  const style: CSSProperties = {
    ...getAisleStyle(getAisle(categoryKey)),
    left: `${100 * slot.left}%`,
    top: `${100 * slot.top}%`,
    width: `${100 * slot.width}%`,
    height: `${100 * slot.height}%`,
  }
  return (
    <div className="line-slot" style={style} title={`${line.display_name}: ${price}, ${change}`}>
      <div className="line-tile" style={getTileSize(line, amount)} />
      <div className="line-tile-base" style={getTileSize(line, line.amount_cents)} />
      <div className="line-tile-text">
        <span className="line-tile-name">{line.display_name}</span>
        <span className="line-tile-price">{price}</span>
        <span className="line-tile-change">{change}</span>
        <ProductIcon categoryKey={categoryKey} productName={line.display_name} />
      </div>
    </div>
  )
}

/** El área es el importe, así que cada lado cambia con su raíz cuadrada. */
function getTileSize(line: TimeMachineLine, amount: number): CSSProperties {
  const side = `${100 * Math.sqrt(amount / getHighestAmount(line))}%`
  return { width: side, height: side }
}

function AmountsTable({ data, monthIndex }: { data: TimeMachine; monthIndex: number }) {
  return (
    <table>
      <thead>
        <tr>
          <th scope="col">Producto</th>
          <th scope="col" className="number">
            {formatMonth(data.base_month)}
          </th>
          <th scope="col" className="number">
            {formatMonth(data.months[monthIndex] ?? data.base_month)}
          </th>
          <th scope="col" className="number optional-column">
            Cambio
          </th>
        </tr>
      </thead>
      <tbody>
        {data.lines.map((line, index) => (
          <tr key={index}>
            <td>
              <Link to={`/productos/${line.product_id}`}>{line.display_name}</Link>
            </td>
            <td className="number">{formatMoney(line.amount_cents)}</td>
            <td className="number">
              {formatMoney(getAmount(line, monthIndex))}
              {isEstimated(line, monthIndex) && <span className="row-detail">Estimado</span>}
            </td>
            <td className="number optional-column">
              {describeChange(getAmount(line, monthIndex), line.amount_cents)}
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  )
}

/** Un año antes, si hay datos. Si la compra es de las primeras, el último mes. */
function chooseFirstMonth({ months, base_month: baseMonth }: TimeMachine): number {
  const baseIndex = months.indexOf(baseMonth)
  return baseIndex >= 12 ? baseIndex - 12 : months.length - 1
}

function describeTotal(total: number, baseTotal: number, month: string, baseMonth: string) {
  if (month === baseMonth) {
    return `En ${formatMonth(baseMonth)}, esta compra cuesta ${formatMoney(baseTotal)}.`
  }
  const share = Math.abs(total / baseTotal - 1)
  const date = formatMonth(baseMonth)
  const start = `Con los precios de ${formatMonth(month)} costaría ${formatMoney(total)}`
  if (share < 0.0005) return `${start}, lo mismo que en ${date}.`
  const difference = `${formatMoney(Math.abs(total - baseTotal))} ${total > baseTotal ? 'más' : 'menos'}`
  return `${start}: ${difference} que en ${date}, un ${formatShare(share)}.`
}

function describeChange(amount: number, base: number): string {
  if (amount === base) return 'Igual'
  return `${amount > base ? '▲' : '▼'} ${formatShare(Math.abs(amount / base - 1))}`
}

const getAmount = (line: TimeMachineLine, monthIndex: number) =>
  line.amounts[monthIndex]?.amount_cents ?? line.amount_cents

const getHighestAmount = (line: TimeMachineLine) =>
  Math.max(line.amount_cents, ...line.amounts.map(({ amount_cents }) => amount_cents))

const isEstimated = (line: TimeMachineLine, monthIndex: number) =>
  line.amounts[monthIndex]?.source === 'estimated'

const sum = (values: number[]) => values.reduce((total, value) => total + value, 0)

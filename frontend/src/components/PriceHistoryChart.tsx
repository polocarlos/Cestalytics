import {
  CartesianGrid,
  ComposedChart,
  Line,
  ReferenceArea,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { PricePoint, TypicalPrice, Unit } from '../api/types'
import { formatDate, formatMoney, formatUnit, parseLocalDate } from '../format'
import { ChartFrame } from './ChartFrame'
import { ChartTooltip } from './ChartTooltip'

const DAY_IN_MS = 24 * 60 * 60 * 1000

interface PriceHistoryChartProps {
  points: PricePoint[]
  unit: Unit
  /** Las bandejas de peso variable no se unen con líneas: cada importe es independiente. */
  isVariable: boolean
  typicalPrice: TypicalPrice | null
}

export function PriceHistoryChart({
  points,
  unit,
  isVariable,
  typicalPrice,
}: PriceHistoryChartProps) {
  const data = points.map((point) => ({
    time: parseLocalDate(point.purchased_at).getTime(),
    euros: point.price_cents / 100,
    point,
  }))

  return (
    <ChartFrame
      title={isVariable ? 'Importe de cada bandeja' : `Precio ${formatUnit(unit)}`}
      note={typicalPrice && 'La banda azul marca el importe habitual.'}
      columns={['Fecha', 'Precio']}
      rows={points.map((point) => [formatDate(point.purchased_at), formatMoney(point.price_cents)])}
    >
      <ResponsiveContainer width="100%" height={280}>
        <ComposedChart data={data} margin={{ top: 12, right: 12, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--color-line)" />
          {typicalPrice && (
            <ReferenceArea
              y1={typicalPrice.low_cents / 100}
              y2={typicalPrice.high_cents / 100}
              fill="var(--color-light-blue)"
              fillOpacity={0.14}
              ifOverflow="extendDomain"
            />
          )}
          <XAxis
            dataKey="time"
            type="number"
            scale="time"
            domain={[`dataMin - ${2 * DAY_IN_MS}`, `dataMax + ${2 * DAY_IN_MS}`]}
            tickFormatter={(time: number) => formatDate(new Date(time).toISOString())}
            tickLine={false}
            axisLine={{ stroke: 'var(--color-line)' }}
            minTickGap={32}
          />
          <YAxis
            width={64}
            domain={getPriceRange(points, typicalPrice)}
            tickFormatter={(euros: number) => formatMoney(euros * 100)}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            cursor={{ stroke: 'var(--color-slate)' }}
            isAnimationActive={false}
            content={({ active, payload }) => {
              const item = payload?.[0]?.payload as (typeof data)[number] | undefined
              if (!active || !item) return null
              return (
                <ChartTooltip
                  value={formatMoney(item.point.price_cents)}
                  label={formatDate(item.point.purchased_at)}
                />
              )
            }}
          />
          <Line
            dataKey="euros"
            // El precio se mantiene hasta la compra siguiente: no se inventan valores.
            type="stepAfter"
            stroke="var(--color-shelf-blue)"
            strokeWidth={isVariable ? 0 : 2}
            dot={{
              r: 5,
              fill: 'var(--color-shelf-blue)',
              stroke: 'var(--color-white)',
              strokeWidth: 2,
            }}
            activeDot={{ r: 7 }}
            isAnimationActive={false}
          />
        </ComposedChart>
      </ResponsiveContainer>
    </ChartFrame>
  )
}

/** Deja aire por encima y por debajo, también si el precio no ha cambiado nunca. */
function getPriceRange(points: PricePoint[], typicalPrice: TypicalPrice | null): [number, number] {
  const prices = points.map((point) => point.price_cents)
  if (typicalPrice) {
    prices.push(typicalPrice.low_cents, typicalPrice.high_cents)
  }
  const lowest = Math.min(...prices)
  const highest = Math.max(...prices)
  const margin = Math.max(20, (highest - lowest) * 0.15)
  // Se redondea a decenas de céntimo para que el eje muestre cifras limpias.
  const start = Math.max(0, Math.floor((lowest - margin) / 10) * 10)
  const end = Math.ceil((highest + margin) / 10) * 10
  return [start / 100, end / 100]
}

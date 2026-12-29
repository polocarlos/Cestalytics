import {
  CartesianGrid,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import type { PriceIndex } from '../api/types'
import { formatIndex, formatMonth, formatShortMonth } from '../format'
import { ChartFrame } from './ChartFrame'

/** Las dos líneas parten de 100, así que la distancia entre ellas se lee en puntos. */
export function PriceIndexChart({ months }: { months: PriceIndex['months'] }) {
  return (
    <ChartFrame
      title="Precios desde el inicio"
      note="El primer mes vale 100."
      columns={['Mes', 'Tu compra', 'Alimentos (INE)']}
      rows={months.map(({ month, personal, official }) => [
        formatMonth(month),
        formatIndex(personal),
        official === null ? 'Sin publicar' : formatIndex(official),
      ])}
    >
      <ul className="line-legend">
        <li className="line-legend-personal">Tu compra habitual</li>
        <li className="line-legend-official">Alimentos en España, INE</li>
      </ul>
      <ResponsiveContainer width="100%" height={240}>
        <LineChart data={months} margin={{ top: 8, right: 8, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--color-line)" />
          <XAxis
            dataKey="month"
            tickFormatter={formatShortMonth}
            tickLine={false}
            axisLine={{ stroke: 'var(--color-line)' }}
            minTickGap={24}
          />
          <YAxis
            width={40}
            domain={[
              (lowest: number) => Math.floor(lowest - 1),
              (highest: number) => Math.ceil(highest + 1),
            ]}
            allowDecimals={false}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            cursor={{ stroke: 'var(--color-slate)' }}
            isAnimationActive={false}
            content={({ active, payload }) => {
              const item = payload?.[0]?.payload as PriceIndex['months'][number] | undefined
              if (!active || !item) return null
              return (
                <div className="chart-tooltip">
                  <strong>{formatMonth(item.month)}</strong>
                  <span>Tu compra: {formatIndex(item.personal)}</span>
                  {item.official !== null && <span>INE: {formatIndex(item.official)}</span>}
                </div>
              )
            }}
          />
          <Line
            dataKey="official"
            type="linear"
            stroke="var(--color-shelf-blue)"
            strokeWidth={2}
            strokeDasharray="5 4"
            dot={false}
            isAnimationActive={false}
          />
          <Line
            dataKey="personal"
            type="linear"
            stroke="var(--color-white)"
            strokeWidth={3}
            dot={false}
            isAnimationActive={false}
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartFrame>
  )
}

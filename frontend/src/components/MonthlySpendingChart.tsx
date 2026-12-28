import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import type { Summary } from '../api/types'
import { formatMoney, formatMonth, formatShortMonth, listMonths } from '../format'
import { ChartFrame } from './ChartFrame'
import { ChartTooltip } from './ChartTooltip'

interface MonthBar {
  month: string
  /** Nulo si no hay tickets de ese mes. */
  euros: number | null
  purchases: number
}

export function MonthlySpendingChart({ months }: { months: Summary['months'] }) {
  const bars = fillMissingMonths(months)
  const hasGaps = bars.some((bar) => bar.euros === null)

  return (
    <ChartFrame
      title="Gasto por mes"
      note={hasGaps && 'Los huecos son meses sin tickets, no meses sin gasto.'}
      columns={['Mes', 'Gasto', 'Compras']}
      rows={bars.map((bar) => [
        formatMonth(bar.month),
        bar.euros === null ? 'Sin tickets' : formatMoney(bar.euros * 100),
        String(bar.purchases),
      ])}
    >
      <ResponsiveContainer width="100%" height={280}>
        <BarChart data={bars} margin={{ top: 8, right: 0, bottom: 0, left: 0 }}>
          <CartesianGrid vertical={false} stroke="var(--color-line)" />
          <XAxis
            dataKey="month"
            tickFormatter={formatShortMonth}
            tickLine={false}
            axisLine={{ stroke: 'var(--color-line)' }}
            minTickGap={16}
          />
          <YAxis
            width={56}
            tickFormatter={(euros: number) => `${euros} €`}
            tickLine={false}
            axisLine={false}
          />
          <Tooltip
            cursor={{ fill: 'var(--color-frost)' }}
            isAnimationActive={false}
            content={({ active, payload }) => {
              const bar = payload?.[0]?.payload as MonthBar | undefined
              if (!active || !bar || bar.euros === null) return null
              const purchases = bar.purchases === 1 ? '1 compra' : `${bar.purchases} compras`
              return (
                <ChartTooltip
                  value={formatMoney(bar.euros * 100)}
                  label={`${formatMonth(bar.month)}, ${purchases}`}
                />
              )
            }}
          />
          <Bar
            dataKey="euros"
            fill="var(--color-shelf-blue)"
            maxBarSize={24}
            radius={[4, 4, 0, 0]}
            isAnimationActive={false}
          />
        </BarChart>
      </ResponsiveContainer>
    </ChartFrame>
  )
}

function fillMissingMonths(months: Summary['months']): MonthBar[] {
  const first = months[0]
  const last = months.at(-1)
  if (!first || !last) return []

  const byMonth = new Map(months.map((month) => [month.month, month]))
  return listMonths(first.month, last.month).map((month) => {
    const data = byMonth.get(month)
    return {
      month,
      euros: data ? data.spent_cents / 100 : null,
      purchases: data?.purchase_count ?? 0,
    }
  })
}

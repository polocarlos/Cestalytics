import { Bar, BarChart, ResponsiveContainer, Tooltip, YAxis } from 'recharts'
import { useCategoryKeys } from '../api/queries'
import type { CategorySpending } from '../api/types'
import { getAisle, getAisleStyle } from '../aisles'
import { formatMoney, formatMonth, formatShortMonth, listMonths } from '../format'
import { ChartFrame } from './ChartFrame'
import { ChartTooltip } from './ChartTooltip'

interface GroupTrend {
  name: string
  /** Una categoría cualquiera del grupo: todas son del mismo pasillo. */
  categoryId: number | null
  months: { month: string; cents: number }[]
  total: number
}

/** Un gráfico pequeño por grupo, todos con la misma escala para poder compararlos. */
export function GroupTrends({ categories }: { categories: CategorySpending[] }) {
  const getCategoryKey = useCategoryKeys()
  const months = findMonths(categories)
  const trends = buildTrends(categories, months)
  const highest = Math.max(...trends.flatMap((trend) => trend.months.map(({ cents }) => cents)), 1)

  return (
    <ChartFrame
      title="Evolución de la cesta"
      note="Todos los gráficos comparten la misma escala."
      columns={['Mes', ...trends.map((trend) => trend.name)]}
      rows={months.map((month, index) => [
        formatMonth(month),
        ...trends.map((trend) => formatMoney(trend.months[index]?.cents ?? 0)),
      ])}
    >
      <ul className="group-trends">
        {trends.map((trend) => (
          <li key={trend.name} style={getAisleStyle(getAisle(getCategoryKey(trend.categoryId)))}>
            <h3>{trend.name}</h3>
            <ResponsiveContainer width="100%" height={84}>
              <BarChart data={trend.months} margin={{ top: 4, right: 0, bottom: 0, left: 0 }}>
                <YAxis hide domain={[0, highest]} />
                <Tooltip
                  cursor={{ fill: 'var(--chart-cursor)' }}
                  isAnimationActive={false}
                  content={({ active, payload }) => {
                    const item = payload?.[0]?.payload as GroupTrend['months'][number] | undefined
                    if (!active || !item) return null
                    return (
                      <ChartTooltip
                        value={formatMoney(item.cents)}
                        label={formatMonth(item.month)}
                      />
                    )
                  }}
                />
                <Bar
                  dataKey="cents"
                  fill="var(--aisle-muted)"
                  maxBarSize={24}
                  radius={[2, 2, 0, 0]}
                  isAnimationActive={false}
                />
              </BarChart>
            </ResponsiveContainer>
            <div className="group-trend-axis" aria-hidden="true">
              <span>{formatShortMonth(months[0] ?? '')}</span>
              {months.length > 1 && <span>{formatShortMonth(months.at(-1) ?? '')}</span>}
            </div>
          </li>
        ))}
      </ul>
    </ChartFrame>
  )
}

function findMonths(categories: CategorySpending[]): string[] {
  const withData = categories.flatMap((category) => Object.keys(category.cents_by_month)).sort()
  const first = withData[0]
  const last = withData.at(-1)
  return first && last ? listMonths(first, last) : []
}

function buildTrends(categories: CategorySpending[], months: string[]): GroupTrend[] {
  const groups = Map.groupBy(categories, (category) => category.group_name)
  return [...groups]
    .map(([name, members]) => ({
      name,
      categoryId: members[0]?.category_id ?? null,
      months: months.map((month) => ({
        month,
        cents: members.reduce((sum, member) => sum + (member.cents_by_month[month] ?? 0), 0),
      })),
      total: members.reduce((sum, member) => sum + member.spent_cents, 0),
    }))
    .sort((a, b) => b.total - a.total)
}

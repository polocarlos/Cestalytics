interface ChartTooltipProps {
  value: string
  label: string
}

export function ChartTooltip({ value, label }: ChartTooltipProps) {
  return (
    <div className="chart-tooltip">
      <strong>{value}</strong>
      <span>{label}</span>
    </div>
  )
}

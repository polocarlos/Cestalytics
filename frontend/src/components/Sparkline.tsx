import type { PricePoint } from '../api/types'
import { getSparklinePoints, getStepPath, SPARKLINE_HEIGHT, SPARKLINE_WIDTH } from '../sparkline'

interface SparklineProps {
  prices: PricePoint[]
  /** Los importes de las bandejas de peso variable no se unen: son independientes. */
  isVariable: boolean
}

/** Evolución del precio en miniatura. El cambio se lee en la columna siguiente. */
export function Sparkline({ prices, isVariable }: SparklineProps) {
  const points = getSparklinePoints(prices)
  if (points.length === 0) return null
  const dots = isVariable ? points : points.slice(-1)

  return (
    <svg
      viewBox={`0 0 ${SPARKLINE_WIDTH} ${SPARKLINE_HEIGHT}`}
      className="sparkline"
      aria-hidden="true"
    >
      {!isVariable && <path d={getStepPath(points)} />}
      {dots.map(({ x, y }, index) => (
        <circle key={index} cx={x} cy={y} r={isVariable ? 2 : 3.5} />
      ))}
    </svg>
  )
}

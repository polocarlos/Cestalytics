import { Link } from 'react-router'
import { usePriceChanges, useSummary } from '../api/queries'
import type { ProductPriceChange, Summary } from '../api/types'
import { EmptyState } from '../components/EmptyState'
import { MonthlySpendingChart } from '../components/MonthlySpendingChart'
import { PageTitle } from '../components/PageTitle'
import { PeriodFilter } from '../components/PeriodFilter'
import { PriceShelf } from '../components/PriceShelf'
import { QueryState } from '../components/QueryState'
import { formatMoney, formatMonth, toIsoDate } from '../format'
import { ALL_TIME, usePeriod } from '../period'

const TAGS_PER_SHELF = 4

export function SummaryPage() {
  const { selection } = usePeriod()
  const summary = useSummary(selection.period)
  const priceChanges = usePriceChanges(selection.period)

  return (
    <QueryState query={summary}>
      {(data) => {
        const hasData = data.months.length > 0
        if (!hasData && selection.preset === ALL_TIME.preset && data.needs_review_count === 0) {
          return <EmptyState pageName="Resumen" />
        }
        return (
          <>
            <PeriodFilter />
            <ReviewNotice count={data.needs_review_count} />
            {hasData ? (
              <>
                <Headline summary={data} />
                <MonthlySpendingChart months={data.months} />
                <QueryState query={priceChanges}>
                  {(changes) => <PriceChanges changes={changes} />}
                </QueryState>
              </>
            ) : (
              <PageTitle name="Resumen">No hay tickets en este periodo</PageTitle>
            )}
          </>
        )
      }}
    </QueryState>
  )
}

function ReviewNotice({ count }: { count: number }) {
  if (count === 0) return null
  const text =
    count === 1
      ? 'Hay 1 ticket por revisar. No cuenta'
      : `Hay ${count} tickets por revisar. No cuentan`
  return (
    <p className="notice">
      {text} en los análisis hasta que lo aceptes. <Link to="/tickets?estado=revisar">Revisar</Link>
    </p>
  )
}

function Headline({ summary }: { summary: Summary }) {
  const latest = summary.months.at(-1)
  if (!latest) return null
  const isCurrentMonth = latest.month === toIsoDate(new Date()).slice(0, 7)
  const purchases = formatPurchases(latest.purchase_count)

  return (
    <>
      <PageTitle name="Resumen">
        En {formatMonth(latest.month)} {isCurrentMonth ? 'llevas gastados' : 'gastaste'}{' '}
        {formatMoney(latest.spent_cents)} en {purchases}
      </PageTitle>
      <p className="lead">
        En todo el periodo suman {formatMoney(summary.spent_cents)} en{' '}
        {formatPurchases(summary.purchase_count)}
        {summary.average_purchase_cents !== null &&
          `, con una media de ${formatMoney(summary.average_purchase_cents)} por compra`}
        .
      </p>
    </>
  )
}

const formatPurchases = (count: number) => (count === 1 ? '1 compra' : `${count} compras`)

function PriceChanges({ changes }: { changes: ProductPriceChange[] }) {
  const rises = changes.filter((change) => change.percent > 0).slice(0, TAGS_PER_SHELF)
  const drops = changes
    .filter((change) => change.percent < 0)
    .slice(-TAGS_PER_SHELF)
    .reverse()

  if (rises.length === 0 && drops.length === 0) {
    return (
      <section>
        <h2>Cambios de precio</h2>
        <p>
          Aparecerán cuando compres un mismo producto en tres fechas distintas y su precio cambie.
        </p>
      </section>
    )
  }
  return (
    <>
      {rises.length > 0 && (
        <section>
          <h2>Lo que más ha subido</h2>
          <PriceShelf changes={rises} />
        </section>
      )}
      {drops.length > 0 && (
        <section>
          <h2>Lo que más ha bajado</h2>
          <PriceShelf changes={drops} />
        </section>
      )}
      <p className="muted">Se compara la primera compra del periodo con la última.</p>
    </>
  )
}

import { Link } from 'react-router'
import { useBasket, usePriceChanges, usePriceIndex, useReceipts, useSummary } from '../api/queries'
import type { ProductPriceChange, Summary } from '../api/types'
import { AisleBars } from '../components/AisleSpending'
import { EmptyState } from '../components/EmptyState'
import { MonthlySpendingChart } from '../components/MonthlySpendingChart'
import { PageHeader } from '../components/PageHeader'
import { PeriodFilter } from '../components/PeriodFilter'
import { PriceChangeTable } from '../components/PriceChangeTable'
import { QueryState } from '../components/QueryState'
import { SpendingBySupermarket } from '../components/SpendingBySupermarket'
import { SupermarketName } from '../components/SupermarketFilter'
import { formatDate, formatMoney, formatMonth, formatPurchases, toIsoDate } from '../format'
import { ALL_TIME, usePeriod } from '../period'
import { getToday } from '../publicDemo'
import { compareWithOfficial, describePercent } from '../priceIndex'

const PRODUCTS_PER_TABLE = 5
const LATEST_PURCHASES = 5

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
            <SummaryHeader summary={data} />
            <ReviewNotice count={data.needs_review_count} />
            {hasData && (
              <>
                <QueryState query={priceChanges}>
                  {(changes) => <PriceChanges changes={changes} />}
                </QueryState>
                <div className="two-columns">
                  <SpendingByAisle />
                  <div>
                    <SpendingBySupermarket chains={data.chains} />
                    <PriceIndexSummary />
                    <LatestPurchases />
                  </div>
                </div>
              </>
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

function SummaryHeader({ summary }: { summary: Summary }) {
  const latest = summary.months.at(-1)
  if (!latest) {
    return (
      <PageHeader
        name="Resumen"
        title="No hay tickets en este periodo"
        controls={<PeriodFilter />}
      />
    )
  }
  const isCurrentMonth = latest.month === toIsoDate(getToday()).slice(0, 7)
  const purchases = formatPurchases(latest.purchase_count)

  return (
    <PageHeader
      name="Resumen"
      title={
        <>
          En {formatMonth(latest.month)} {isCurrentMonth ? 'llevas gastados' : 'gastaste'}{' '}
          {formatMoney(latest.spent_cents)} en {purchases}
        </>
      }
      lead={
        <>
          En todo el periodo suman {formatMoney(summary.spent_cents)} en{' '}
          {formatPurchases(summary.purchase_count)}
          {summary.average_purchase_cents !== null &&
            `, con una media de ${formatMoney(summary.average_purchase_cents)} por compra`}
          .
        </>
      }
      controls={<PeriodFilter />}
    >
      <MonthlySpendingChart months={summary.months} />
    </PageHeader>
  )
}

/** Las últimas compras de todas, aunque el periodo elegido sea otro. */
function LatestPurchases() {
  const { data: receipts } = useReceipts()
  if (!receipts) return null
  const purchases = receipts.filter(
    ({ kind, status }) => kind === 'purchase' && status !== 'needs_review',
  )
  return (
    <section className="panel">
      <div className="section-heading">
        <h2>Últimas compras</h2>
        <Link to="/tickets">Ver todos los tickets</Link>
      </div>
      <table className="compact-table">
        <thead className="visually-hidden">
          <tr>
            <th scope="col">Fecha</th>
            <th scope="col">Productos</th>
            <th scope="col">Total</th>
          </tr>
        </thead>
        <tbody>
          {purchases.slice(0, LATEST_PURCHASES).map((receipt) => (
            <tr key={receipt.id}>
              <td>
                <Link to={`/tickets/${receipt.id}`}>{formatDate(receipt.purchased_at)}</Link>
              </td>
              <td className="muted">
                <SupermarketName chain={receipt.store.chain} />
                {receipt.line_count === 1 ? '1 producto' : `${receipt.line_count} productos`}
              </td>
              <td className="number">{formatMoney(receipt.total_cents)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

function PriceIndexSummary() {
  const { data: index } = usePriceIndex()
  const comparison = index && compareWithOfficial(index)
  if (!comparison) return null
  return (
    <section className="panel">
      <h2>Tu compra y el IPC</h2>
      <p>
        Desde {formatMonth(comparison.start)}, tu compra habitual{' '}
        <strong>{describePercent(comparison.personalPercent)}</strong>. Los alimentos en España{' '}
        <strong>{describePercent(comparison.officialPercent)}</strong>.
      </p>
      <Link to="/precios">Ver el índice de precios</Link>
    </section>
  )
}

function SpendingByAisle() {
  const { selection } = usePeriod()
  const basket = useBasket(selection.period)
  return (
    <section className="panel">
      <div className="section-heading">
        <h2>En qué se va el dinero</h2>
        <Link to="/cesta">Ver la cesta</Link>
      </div>
      <QueryState query={basket}>{(data) => <AisleBars categories={data} />}</QueryState>
    </section>
  )
}

function PriceChanges({ changes }: { changes: ProductPriceChange[] }) {
  const rises = changes.filter((change) => change.percent > 0).slice(0, PRODUCTS_PER_TABLE)
  const drops = changes
    .filter((change) => change.percent < 0)
    .slice(-PRODUCTS_PER_TABLE)
    .reverse()

  if (rises.length === 0 && drops.length === 0) {
    return (
      <section className="panel">
        <h2>Cambios de precio</h2>
        <p>
          Aparecerán cuando compres un mismo producto en tres fechas distintas y su precio cambie.
        </p>
      </section>
    )
  }
  return (
    <>
      <div className="two-columns">
        <PriceChangeTable title="Lo que más ha subido" changes={rises} />
        <PriceChangeTable title="Lo que más ha bajado" changes={drops} />
      </div>
      <p className="table-note">Se compara la primera compra del periodo con la última.</p>
    </>
  )
}

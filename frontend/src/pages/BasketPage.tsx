import { useBasket, useEssentials, useVat } from '../api/queries'
import type { VatTotal } from '../api/types'
import { CategoryBars } from '../components/CategoryBars'
import { DataTable } from '../components/ChartFrame'
import { EmptyState } from '../components/EmptyState'
import { EssentialsPanel } from '../components/EssentialsPanel'
import { GroupTrends } from '../components/GroupTrends'
import { PageTitle } from '../components/PageTitle'
import { PeriodFilter } from '../components/PeriodFilter'
import { QueryState } from '../components/QueryState'
import { formatMoney, formatVatRate } from '../format'
import { ALL_TIME, usePeriod } from '../period'

export function BasketPage() {
  const { selection } = usePeriod()
  const basket = useBasket(selection.period)
  const essentials = useEssentials(selection.period)
  const vat = useVat(selection.period)

  return (
    <QueryState query={basket}>
      {(categories) => {
        if (categories.length === 0 && selection.preset === ALL_TIME.preset) {
          return <EmptyState pageName="Cesta" />
        }
        return (
          <>
            <PageTitle name="Cesta" />
            <PeriodFilter />
            {categories.length === 0 ? (
              <p>No hay tickets en este periodo.</p>
            ) : (
              <>
                <QueryState query={essentials}>
                  {(data) => <EssentialsPanel essentials={data} />}
                </QueryState>
                <section>
                  <h2>Gasto por categoría</h2>
                  <CategoryBars categories={categories} />
                </section>
                <GroupTrends categories={categories} />
                <QueryState query={vat}>{(totals) => <VatTable totals={totals} />}</QueryState>
              </>
            )}
          </>
        )
      }}
    </QueryState>
  )
}

function VatTable({ totals }: { totals: VatTotal[] }) {
  const totalTax = totals.reduce((sum, { tax_cents }) => sum + tax_cents, 0)
  return (
    <section>
      <h2 id="vat-title">IVA pagado</h2>
      <p>
        Has pagado {formatMoney(totalTax)} de IVA. Es la suma exacta de lo impreso en los tickets.
      </p>
      <DataTable
        labelledBy="vat-title"
        columns={['Tipo', 'Base', 'IVA']}
        rows={totals.map((total) => [
          formatVatRate(total.rate_bp),
          formatMoney(total.base_cents),
          formatMoney(total.tax_cents),
        ])}
      />
    </section>
  )
}

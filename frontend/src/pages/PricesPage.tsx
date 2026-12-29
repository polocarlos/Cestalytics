import type { ReactNode } from 'react'
import { Link, useSearchParams } from 'react-router'
import {
  type TimeMachineSource,
  useCategoryKeys,
  usePriceIndex,
  useProducts,
  useReceipts,
  useTimeMachine,
} from '../api/queries'
import type { IndexProduct, PriceIndex, ReceiptListItem } from '../api/types'
import { EmptyState } from '../components/EmptyState'
import { PageHeader } from '../components/PageHeader'
import { PriceIndexChart } from '../components/PriceIndexChart'
import { ProductIcon } from '../components/ProductIcon'
import { QueryState } from '../components/QueryState'
import { TimeMachineView } from '../components/TimeMachineView'
import {
  formatChange,
  formatDate,
  formatIndex,
  formatMoney,
  formatMonth,
  formatShare,
} from '../format'
import { getRandomSeed } from '../publicDemo'
import { useSupermarketNames } from '../supermarket'
import { compareWithOfficial, describePercent } from '../priceIndex'

const PRODUCTS_PER_LIST = 5

export function PricesPage() {
  const receipts = useReceipts()
  const index = usePriceIndex()
  return (
    <QueryState query={receipts}>
      {(data) => {
        if (data.length === 0) return <EmptyState pageName="Precios" />
        const purchases = data.filter(
          ({ kind, status }) => kind === 'purchase' && status !== 'needs_review',
        )
        return (
          <QueryState query={index}>
            {(priceIndex) => (
              <>
                <IndexHeader index={priceIndex} />
                {priceIndex && <Influences index={priceIndex} />}
                {purchases.length > 0 && <OtherDate purchases={purchases} />}
                {priceIndex && <Method index={priceIndex} />}
              </>
            )}
          </QueryState>
        )
      }}
    </QueryState>
  )
}

function IndexHeader({ index }: { index: PriceIndex | null }) {
  const comparison = index && compareWithOfficial(index)
  if (!comparison) {
    return (
      <PageHeader
        name="Precios"
        lead="Tu índice de precios aparecerá cuando tengas 10 alimentos comprados en más de 5 fechas."
      />
    )
  }
  return (
    <PageHeader
      name="Precios"
      title={`Tu compra habitual ${describePercent(comparison.personalPercent)}`}
      lead={
        <>
          Desde {formatMonth(comparison.start)} hasta {formatMonth(comparison.end)}. En ese tiempo,
          el precio de los alimentos en España {describePercent(comparison.officialPercent)}, según
          el INE.
        </>
      }
    >
      <PriceIndexChart months={index.months} />
    </PageHeader>
  )
}

function OtherDate({ purchases }: { purchases: ReceiptListItem[] }) {
  // La compra va en la dirección para poder enlazarla desde un ticket.
  const [parameters, setParameters] = useSearchParams()
  const seed = parameters.get('azar')
  const wanted = Number(parameters.get('ticket'))
  const receipt = purchases.find(({ id }) => id === wanted) ?? purchases[0]
  if (!receipt) return null
  const source: TimeMachineSource = seed ? { seed: Number(seed) } : { receiptId: receipt.id }

  return (
    // La clave vuelve a elegir el mes al cambiar de compra.
    <section className="panel" aria-labelledby="other-date-title">
      <h2 id="other-date-title">La misma compra, en otra fecha</h2>
      <MovedPurchase key={JSON.stringify(source)} source={source}>
        <div className="filters">
          <label>
            Compra
            <select
              value={seed ? '' : receipt.id}
              onChange={(event) => setParameters({ ticket: event.target.value }, { replace: true })}
            >
              {seed && <option value="">Productos al azar</option>}
              {purchases.map(({ id, purchased_at, total_cents }) => (
                <option key={id} value={id}>
                  {formatDate(purchased_at)}, {formatMoney(total_cents)}
                </option>
              ))}
            </select>
          </label>
          <button
            type="button"
            className="button-secondary"
            onClick={() => setParameters({ azar: String(getRandomSeed()) }, { replace: true })}
          >
            {seed ? 'Probar con otros productos' : 'Productos al azar por 40-50 €'}
          </button>
        </div>
      </MovedPurchase>
    </section>
  )
}

interface MovedPurchaseProps {
  source: TimeMachineSource
  children: ReactNode
}

function MovedPurchase({ source, children }: MovedPurchaseProps) {
  const timeMachine = useTimeMachine(source)
  return (
    <div className="time-machine-frame">
      <QueryState query={timeMachine}>
        {(data) =>
          data ? (
            <TimeMachineView data={data}>{children}</TimeMachineView>
          ) : (
            <>
              {children}
              <p>
                Todavía no hay productos suficientes para reunir 40 €. Hacen falta alimentos
                comprados en tres fechas.
              </p>
            </>
          )
        }
      </QueryState>
    </div>
  )
}

function Influences({ index }: { index: PriceIndex }) {
  const rises = index.products.filter(({ contribution }) => contribution >= 0.01)
  const drops = index.products.filter(({ contribution }) => contribution <= -0.01).reverse()
  return (
    <div className="two-columns">
      <InfluenceList title="Lo que más encarece tu compra" products={rises} />
      <InfluenceList title="Lo que más la abarata" products={drops} />
    </div>
  )
}

function Method({ index }: { index: PriceIndex }) {
  return (
    <section className="panel">
      <h2>Cómo se calcula</h2>
      <div className="text-columns">
        <p>
          Cuentan los {index.products.length} alimentos y bebidas sin alcohol que has comprado en
          más de 5 fechas: el {formatShare(index.spending_share)} de todo tu gasto. Cada uno se
          compara consigo mismo y pesa según lo que gastas en él, así que comprar cosas más caras no
          cuenta como una subida.
        </p>
        <p>
          Si pasas más de 3 meses sin comprar un producto, deja de contar hasta que vuelvas a
          comprarlo. Las bandejas de peso variable quedan fuera, porque el ticket no dice cuánto
          pesan. El dato oficial es el IPC de alimentos y bebidas no alcohólicas del INE.
        </p>
      </div>
    </section>
  )
}

function InfluenceList({ title, products }: { title: string; products: IndexProduct[] }) {
  const getCategoryKey = useCategoryKeys()
  const getSupermarketName = useSupermarketNames()
  const { data: allProducts } = useProducts()
  const findChain = (productId: number) => allProducts?.find(({ id }) => id === productId)?.chain
  return (
    <section className="panel">
      <h2>{title}</h2>
      {products.length === 0 ? (
        <p>Ningún producto, por ahora.</p>
      ) : (
        <table className="compact-table">
          <thead>
            <tr>
              <th scope="col">Producto</th>
              <th scope="col" className="number">
                Su precio
              </th>
              <th scope="col" className="number">
                Puntos en tu índice
              </th>
            </tr>
          </thead>
          <tbody>
            {products.slice(0, PRODUCTS_PER_LIST).map((product) => (
              <tr key={product.product_id}>
                <td>
                  <div className="with-icon">
                    <ProductIcon
                      categoryKey={getCategoryKey(product.category_id)}
                      productName={product.display_name}
                    />
                    <div>
                      <Link to={`/productos/${product.product_id}`}>{product.display_name}</Link>
                      <span className="row-detail">
                        {getSupermarketName(findChain(product.product_id))}
                      </span>
                    </div>
                  </div>
                </td>
                <td className="number">{formatChange(product.percent)}</td>
                <td className="number">
                  {product.contribution > 0 ? '+' : '−'}
                  {formatIndex(Math.abs(product.contribution))}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </section>
  )
}

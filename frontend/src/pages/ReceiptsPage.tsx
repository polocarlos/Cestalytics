import { useContext, useEffect, useRef } from 'react'
import { Link, useParams, useSearchParams } from 'react-router'
import { useCategoryKeys, useDeleteAllData, useReceipt, useReceipts } from '../api/queries'
import type { ReceiptListItem } from '../api/types'
import { sumByAisle } from '../aisles'
import { ActionError } from '../components/ActionError'
import { AisleLegend, AisleMix } from '../components/AisleSpending'
import { ConfirmButton } from '../components/ConfirmButton'
import { EmptyState } from '../components/EmptyState'
import { LocalOnly } from '../components/LocalOnly'
import { PageHeader } from '../components/PageHeader'
import { QueryState } from '../components/QueryState'
import { ReceiptPaper } from '../components/ReceiptPaper'
import { SupermarketFilter, SupermarketName } from '../components/SupermarketFilter'
import { getStoreAddress, getStoreName, SupermarketContext } from '../supermarket'
import { API_BASE } from '../demo'
import { formatDate, formatMoney, formatMonthOfYear, parseLocalDate } from '../format'
import { ReceiptDetails } from './ReceiptDetails'

/** Lista de tickets con el elegido al lado. Sin elegir ninguno, muestra el último. */
export function ReceiptsPage() {
  const receipts = useReceipts()
  const { receiptId } = useParams()
  const { chain } = useContext(SupermarketContext)
  return (
    <QueryState query={receipts}>
      {(data) => {
        if (data.length === 0) return <EmptyState pageName="Tickets" />
        const fromChain = data.filter(({ store }) => chain === '' || store.chain === chain)
        if (receiptId === undefined) return <ReceiptOverview receipts={fromChain} />
        const selected = data.find(({ id }) => id === Number(receiptId))
        return selected ? (
          <SelectedReceipt receipts={fromChain} selected={selected} />
        ) : (
          <PageHeader
            name="Ticket"
            title="Este ticket no existe"
            lead={<Link to="/tickets">Ver todos los tickets</Link>}
          />
        )
      }}
    </QueryState>
  )
}

function ReceiptOverview({ receipts }: { receipts: ReceiptListItem[] }) {
  const [parameters, setParameters] = useSearchParams()
  const onlyPending = parameters.get('estado') === 'revisar'
  const pending = receipts.filter(({ status }) => status === 'needs_review')
  const visible = onlyPending ? pending : receipts
  const [latest] = visible

  return (
    <>
      <PageHeader
        name="Tickets"
        lead={
          <>
            <span role="status">
              {visible.length === 1 ? '1 ticket' : `${visible.length} tickets`}
            </span>
            . Los colores indican de qué pasillos viene cada compra.
          </>
        }
        controls={
          <div className="filters">
            <SupermarketFilter />
            {(pending.length > 0 || onlyPending) && (
              <label className="checkbox-label">
                <input
                  type="checkbox"
                  checked={onlyPending}
                  onChange={(event) =>
                    setParameters(event.target.checked ? { estado: 'revisar' } : {}, {
                      replace: true,
                    })
                  }
                />
                Ver solo los pendientes de revisar ({pending.length})
              </label>
            )}
          </div>
        }
      />
      <div className="receipt-columns">
        <ReceiptList receipts={visible} selectedId={null} />
        {latest && <ReceiptPreview receipt={latest} />}
      </div>
      <LocalOnly>
        <YourData />
      </LocalOnly>
    </>
  )
}

interface SelectedReceiptProps {
  receipts: ReceiptListItem[]
  selected: ReceiptListItem
}

function SelectedReceipt({ receipts, selected }: SelectedReceiptProps) {
  const isRefund = selected.kind === 'refund'
  const { store } = selected
  return (
    <>
      <PageHeader
        name={isRefund ? 'Devolución' : 'Ticket'}
        title={`${isRefund ? 'Devolución' : 'Compra'} de ${formatMoney(Math.abs(selected.total_cents))}`}
        lead={
          <>
            <SupermarketName chain={store.chain} />
            {getStoreAddress(store)}
            <br />
            <Link to="/tickets">Ver todos los tickets</Link>
          </>
        }
      />
      <div className="receipt-columns receipt-columns-selected">
        <ReceiptList receipts={receipts} selectedId={selected.id} />
        {/* La clave evita que una acción o su error pasen de un ticket a otro. */}
        <ReceiptDetails key={selected.id} receipt={selected} />
      </div>
    </>
  )
}

interface ReceiptListProps {
  receipts: ReceiptListItem[]
  selectedId: number | null
}

function ReceiptList({ receipts, selectedId }: ReceiptListProps) {
  const getCategoryKey = useCategoryKeys()
  const listRef = useRef<HTMLUListElement>(null)

  // Al llegar desde otra pantalla, el ticket elegido puede estar muy abajo. Solo
  // se mueve la lista, no la página.
  useEffect(() => {
    const list = listRef.current
    const item = list?.querySelector('[aria-current]')?.closest('li')
    if (!list || !item) return
    const isVisible =
      item.offsetTop >= list.scrollTop &&
      item.offsetTop + item.offsetHeight <= list.scrollTop + list.clientHeight
    if (!isVisible) list.scrollTop = item.offsetTop
  }, [selectedId])

  return (
    <ul ref={listRef} className="receipt-list" aria-label="Tickets">
      {receipts.map((receipt) => (
        <li key={receipt.id}>
          <Link
            to={`/tickets/${receipt.id}`}
            className="receipt-stub"
            aria-current={receipt.id === selectedId ? 'true' : undefined}
          >
            <span className="visually-hidden">{formatDate(receipt.purchased_at)}</span>
            <span className="receipt-stub-date" aria-hidden="true">
              <strong>{parseLocalDate(receipt.purchased_at).getDate()}</strong>
              {formatMonthOfYear(receipt.purchased_at)}
            </span>
            <span className="receipt-stub-content">
              <span>
                {receipt.line_count === 1 ? '1 producto' : `${receipt.line_count} productos`}
                {receipt.kind === 'refund' && <span className="tag">Devolución</span>}
                {receipt.status === 'needs_review' && (
                  <span className="tag tag-warning">Por revisar</span>
                )}
              </span>
              <span className="row-detail">
                <SupermarketName chain={receipt.store.chain} />
                {getStoreName(receipt.store)}
              </span>
              <AisleMix aisles={sumReceiptByAisle(receipt, getCategoryKey)} />
            </span>
            <span className="receipt-stub-total">{formatMoney(receipt.total_cents)}</span>
          </Link>
        </li>
      ))}
    </ul>
  )
}

function ReceiptPreview({ receipt }: { receipt: ReceiptListItem }) {
  const detail = useReceipt(receipt.id)
  const getCategoryKey = useCategoryKeys()
  return (
    <div className="receipt-preview">
      <QueryState query={detail}>{(data) => <ReceiptPaper receipt={data} />}</QueryState>
      <AisleLegend aisles={sumReceiptByAisle(receipt, getCategoryKey)} />
    </div>
  )
}

function sumReceiptByAisle(
  receipt: ReceiptListItem,
  getCategoryKey: (categoryId: number | null) => string | null,
) {
  return sumByAisle(
    receipt.categories.map(({ category_id, spent_cents }) => ({
      categoryKey: getCategoryKey(category_id),
      cents: spent_cents,
    })),
  )
}

function YourData() {
  const deleteAllData = useDeleteAllData()
  return (
    <section className="panel">
      <h2>Tus datos</h2>
      <p>El fichero CSV se abre con Excel y tiene una fila por producto de cada ticket.</p>
      <div className="button-row">
        <a className="button-secondary" href={`${API_BASE}/export.csv`} download>
          Exportar a CSV
        </a>
        <ConfirmButton
          label="Borrar todos los datos"
          question="¿Borrar todos los datos?"
          isPending={deleteAllData.isPending}
          onConfirm={() => deleteAllData.mutate(undefined)}
        >
          Se borrarán los tickets, las tiendas, el catálogo y tus correcciones. No se puede
          deshacer, pero podrás volver a subir los PDF.
        </ConfirmButton>
      </div>
      <ActionError error={deleteAllData.error} />
    </section>
  )
}

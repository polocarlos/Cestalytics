import { Link, useSearchParams } from 'react-router'
import { useDeleteAllData, useReceipts } from '../api/queries'
import type { ReceiptSummary } from '../api/types'
import { ActionError } from '../components/ActionError'
import { ConfirmButton } from '../components/ConfirmButton'
import { EmptyState } from '../components/EmptyState'
import { PageTitle } from '../components/PageTitle'
import { QueryState } from '../components/QueryState'
import { API_BASE } from '../demo'
import { formatDate, formatMoney } from '../format'

export function ReceiptsPage() {
  const receipts = useReceipts()
  return (
    <QueryState query={receipts}>
      {(data) =>
        data.length === 0 ? <EmptyState pageName="Tickets" /> : <ReceiptList receipts={data} />
      }
    </QueryState>
  )
}

function ReceiptList({ receipts }: { receipts: ReceiptSummary[] }) {
  const [parameters, setParameters] = useSearchParams()
  const onlyPending = parameters.get('estado') === 'revisar'
  const pendingCount = receipts.filter(({ status }) => status === 'needs_review').length
  const visible = onlyPending
    ? receipts.filter(({ status }) => status === 'needs_review')
    : receipts

  return (
    <>
      <PageTitle name="Tickets" />
      {(pendingCount > 0 || onlyPending) && (
        <label className="checkbox-label">
          <input
            type="checkbox"
            checked={onlyPending}
            onChange={(event) =>
              setParameters(event.target.checked ? { estado: 'revisar' } : {}, { replace: true })
            }
          />
          Ver solo los pendientes de revisar ({pendingCount})
        </label>
      )}
      <p role="status" className="muted">
        {visible.length === 1 ? '1 ticket' : `${visible.length} tickets`}
      </p>
      {visible.length > 0 && (
        <table>
          <thead>
            <tr>
              <th scope="col">Fecha</th>
              <th scope="col">Tienda</th>
              <th scope="col" className="number">
                Total
              </th>
            </tr>
          </thead>
          <tbody>
            {visible.map((receipt) => (
              <tr key={receipt.id}>
                <td>
                  <Link to={`/tickets/${receipt.id}`}>{formatDate(receipt.purchased_at)}</Link>
                  {receipt.kind === 'refund' && <span className="tag">Devolución</span>}
                  {receipt.status === 'needs_review' && (
                    <span className="tag tag-warning">Por revisar</span>
                  )}
                </td>
                <td>{receipt.store.address}</td>
                <td className="number">{formatMoney(receipt.total_cents)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
      <YourData />
    </>
  )
}

function YourData() {
  const deleteAllData = useDeleteAllData()
  return (
    <section>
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
          Se borrarán los tickets, las tiendas y tus correcciones. No se puede deshacer, pero podrás
          volver a subir los PDF.
        </ConfirmButton>
      </div>
      <ActionError error={deleteAllData.error} />
    </section>
  )
}

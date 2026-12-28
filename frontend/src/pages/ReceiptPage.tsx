import { useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate, useParams } from 'react-router'
import { useAcceptReceipt, useDeleteReceipt, useReceipt } from '../api/queries'
import type { ReceiptDetail, ReceiptLine } from '../api/types'
import { ActionError } from '../components/ActionError'
import { DataTable } from '../components/ChartFrame'
import { ConfirmButton } from '../components/ConfirmButton'
import { PageTitle } from '../components/PageTitle'
import { QueryState } from '../components/QueryState'
import { formatDate, formatDateTime, formatMoney, formatQuantity, formatVatRate } from '../format'

export function ReceiptPage() {
  const receipt = useReceipt(Number(useParams().receiptId))
  return <QueryState query={receipt}>{(data) => <Receipt receipt={data} />}</QueryState>
}

function Receipt({ receipt }: { receipt: ReceiptDetail }) {
  const { store } = receipt
  const isRefund = receipt.kind === 'refund'
  return (
    <>
      <PageTitle name={isRefund ? 'Devolución' : 'Ticket'}>
        {isRefund ? 'Devolución' : 'Compra'} de {formatMoney(Math.abs(receipt.total_cents))}
      </PageTitle>
      <p className="lead">{formatDateTime(receipt.purchased_at)}</p>
      <p>
        {store.address}, {store.postal_code} {store.city}
        <br />
        Factura {receipt.receipt_number}
        {receipt.refund_of_number && `, devuelve productos de la ${receipt.refund_of_number}`}
      </p>
      {receipt.status === 'needs_review' && <ReviewPanel receipt={receipt} />}
      <LinesTable lines={receipt.lines} />
      <section>
        <h2 id="receipt-vat">IVA impreso en el ticket</h2>
        <DataTable
          labelledBy="receipt-vat"
          columns={['Tipo', 'Base', 'IVA']}
          rows={receipt.vat.map((vat) => [
            formatVatRate(vat.rate_bp),
            formatMoney(vat.base_cents),
            formatMoney(vat.tax_cents),
          ])}
        />
      </section>
      <section>
        <h2>Fichero</h2>
        <ul className="plain-list">
          {receipt.files.map((file, index) => (
            <li key={index}>
              {file.file_name}, agregado el {formatDate(file.imported_at)}
            </li>
          ))}
        </ul>
        <DeleteReceipt receiptId={receipt.id} />
      </section>
    </>
  )
}

function ReviewPanel({ receipt }: { receipt: ReceiptDetail }) {
  const accept = useAcceptReceipt(receipt.id)
  return (
    <div className="notice">
      <p>
        <strong>Por revisar.</strong> {receipt.review_reason} Compáralo con tu PDF. Si lo aceptas,
        contará en los análisis tal como está.
      </p>
      <button
        type="button"
        className="button-secondary"
        disabled={accept.isPending}
        onClick={() => accept.mutate(undefined)}
      >
        Aceptar ticket
      </button>
      <ActionError error={accept.error} />
    </div>
  )
}

function LinesTable({ lines }: { lines: ReceiptLine[] }) {
  const hasInferredVat = lines.some((line) => line.vat_source === 'inferred')
  return (
    <section>
      <h2>Productos</h2>
      <table>
        <thead>
          <tr>
            <th scope="col">Producto</th>
            <th scope="col" className="number">
              IVA
            </th>
            <th scope="col" className="number">
              Importe
            </th>
          </tr>
        </thead>
        <tbody>
          {lines.map((line, index) => (
            <tr key={index}>
              <td>
                <Link to={`/productos/${line.product_id}`} className="raw-name">
                  {line.raw_name}
                </Link>
                {(line.quantity_milli !== 1000 || line.unit === 'kg') && (
                  <span className="line-quantity">{formatQuantity(line)}</span>
                )}
              </td>
              <td className="number">
                <LineVat line={line} />
              </td>
              <td className="number">{formatMoney(line.amount_cents)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <p className="muted">
        El ticket no indica el IVA de cada producto: se calcula a partir de los totales por tipo.
        {hasInferredVat && ' «Deducido» significa que se ha obtenido de otros tickets tuyos.'}
      </p>
    </section>
  )
}

function LineVat({ line }: { line: ReceiptLine }) {
  if (line.vat_rate_bp === null) return <span className="muted">Sin determinar</span>
  return (
    <>
      {formatVatRate(line.vat_rate_bp)}
      {line.vat_source === 'inferred' && <span className="tag">Deducido</span>}
    </>
  )
}

function DeleteReceipt({ receiptId }: { receiptId: number }) {
  const deleteReceipt = useDeleteReceipt(receiptId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const confirmDeletion = () => {
    deleteReceipt.mutate(undefined, {
      onSuccess: async () => {
        await navigate('/tickets')
        queryClient.removeQueries({ queryKey: ['receipts', receiptId] })
        await queryClient.invalidateQueries()
      },
    })
  }

  return (
    <>
      <ConfirmButton
        label="Borrar ticket"
        question="¿Borrar este ticket?"
        isPending={deleteReceipt.isPending}
        onConfirm={confirmDeletion}
      >
        Dejará de contar en los análisis. Podrás volver a subir el PDF.
      </ConfirmButton>
      <ActionError error={deleteReceipt.error} />
    </>
  )
}

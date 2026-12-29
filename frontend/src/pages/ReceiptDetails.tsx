import { useQueryClient } from '@tanstack/react-query'
import { Link, useNavigate } from 'react-router'
import { useAcceptReceipt, useDeleteReceipt, useReceipt } from '../api/queries'
import type { ReceiptDetail, ReceiptListItem, ReceiptSummary } from '../api/types'
import { ActionError } from '../components/ActionError'
import { DataTable } from '../components/ChartFrame'
import { ConfirmButton } from '../components/ConfirmButton'
import { LocalOnly } from '../components/LocalOnly'
import { QueryState } from '../components/QueryState'
import { ReceiptPaper } from '../components/ReceiptPaper'
import { formatDate, formatMoney, formatVatRate } from '../format'

/** El ticket elegido: sus líneas, su IVA y lo que se puede hacer con él. */
export function ReceiptDetails({ receipt }: { receipt: ReceiptSummary }) {
  const detail = useReceipt(receipt.id)
  return (
    <div className="receipt-details">
      {receipt.status === 'needs_review' && <ReviewPanel receipt={receipt} />}
      <QueryState query={detail}>{(data) => <Details receipt={data} />}</QueryState>
    </div>
  )
}

function Details({ receipt }: { receipt: ReceiptDetail }) {
  const sources = new Set(receipt.lines.map((line) => line.vat_source))
  const hasInferredVat = sources.has('inferred') || sources.has('catalog')
  return (
    <>
      <ReceiptPaper receipt={receipt} showsVat />
      {receipt.kind === 'purchase' && receipt.status !== 'needs_review' && (
        <Link className="button-secondary" to={`/precios?ticket=${receipt.id}`}>
          Ver cuánto costaría en otra fecha
        </Link>
      )}
      <p className="muted">
        El ticket no indica el IVA de cada producto: se calcula a partir de los totales por tipo.
        {hasInferredVat &&
          ' El asterisco marca el que se ha deducido de otros tickets tuyos o del catálogo de Mercadona.'}
      </p>
      <section className="panel">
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
      <section className="panel">
        <h2>Origen</h2>
        <p>
          Factura {receipt.receipt_number}
          {receipt.refund_of_number && `, devuelve productos de la ${receipt.refund_of_number}`}
        </p>
        <ul className="plain-list">
          {receipt.files.map((file, index) => (
            <li key={index}>
              {file.file_name}, agregado el {formatDate(file.imported_at)}
            </li>
          ))}
        </ul>
        <LocalOnly>
          <DeleteReceipt receiptId={receipt.id} />
        </LocalOnly>
      </section>
    </>
  )
}

function ReviewPanel({ receipt }: { receipt: ReceiptSummary }) {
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

function DeleteReceipt({ receiptId }: { receiptId: number }) {
  const deleteReceipt = useDeleteReceipt(receiptId)
  const navigate = useNavigate()
  const queryClient = useQueryClient()

  const confirmDeletion = () => {
    deleteReceipt.mutate(undefined, {
      onSuccess: async () => {
        await navigate('/tickets')
        // Se quita antes de la lista para que no se vuelva a pedir el ticket borrado.
        queryClient.setQueryData<ReceiptListItem[]>(['receipts'], (receipts) =>
          receipts?.filter(({ id }) => id !== receiptId),
        )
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

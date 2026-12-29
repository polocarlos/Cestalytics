import { Link } from 'react-router'
import type { ReceiptDetail, ReceiptLine } from '../api/types'
import { getStoreAddress } from '../supermarket'
import { formatDateTime, formatMoney, formatQuantity, formatVatRate } from '../format'

interface ReceiptPaperProps {
  receipt: ReceiptDetail
  /** Añade el IVA de cada línea. */
  showsVat?: boolean
}

/** El ticket, dibujado como el de papel. */
export function ReceiptPaper({ receipt, showsVat = false }: ReceiptPaperProps) {
  return (
    <div className="receipt-paper">
      <p className="receipt-paper-date">{formatDateTime(receipt.purchased_at)}</p>
      <p className="muted">{getStoreAddress(receipt.store)}</p>
      <table>
        <thead className={showsVat ? undefined : 'visually-hidden'}>
          <tr>
            <th scope="col">Producto</th>
            {showsVat && (
              <th scope="col" className="number">
                IVA
              </th>
            )}
            <th scope="col" className="number">
              Importe
            </th>
          </tr>
        </thead>
        <tbody>
          {receipt.lines.map((line, index) => (
            <tr key={index}>
              <td>
                <Link to={`/productos/${line.product_id}`}>{line.raw_name}</Link>
                {(line.quantity_milli !== 1000 || line.unit === 'kg') && (
                  <span className="line-quantity">{formatQuantity(line)}</span>
                )}
              </td>
              {showsVat && (
                <td className="number">
                  <LineVat line={line} />
                </td>
              )}
              <td className="number">{formatMoney(line.amount_cents)}</td>
            </tr>
          ))}
        </tbody>
        <tfoot>
          <tr>
            <th scope="row" colSpan={showsVat ? 2 : 1}>
              Total
            </th>
            <td className="number">{formatMoney(receipt.total_cents)}</td>
          </tr>
        </tfoot>
      </table>
    </div>
  )
}

function LineVat({ line }: { line: ReceiptLine }) {
  if (line.vat_rate_bp === null) return <span className="muted">Sin determinar</span>
  return (
    <>
      {formatVatRate(line.vat_rate_bp)}
      {line.vat_source !== 'proven' && (
        <>
          <span aria-hidden="true"> *</span>
          <span className="visually-hidden">, deducido</span>
        </>
      )}
    </>
  )
}

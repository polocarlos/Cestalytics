import { useContext } from 'react'
import type { Summary } from '../api/types'
import { formatMoney, formatPurchases, formatShare } from '../format'
import { SupermarketContext } from '../supermarket'

/** Reparto del gasto entre supermercados. Con uno solo no aporta nada. */
export function SpendingBySupermarket({ chains }: { chains: Summary['chains'] }) {
  const { present } = useContext(SupermarketContext)
  if (chains.length < 2) return null
  const total = chains.reduce((sum, { spent_cents }) => sum + spent_cents, 0)

  return (
    <section className="panel">
      <h2>Por supermercado</h2>
      <table className="compact-table">
        <thead className="visually-hidden">
          <tr>
            <th scope="col">Supermercado</th>
            <th scope="col" className="optional-column">
              Compras
            </th>
            <th scope="col">Gasto</th>
            <th scope="col">Parte del total</th>
          </tr>
        </thead>
        <tbody>
          {chains.map(({ chain, spent_cents, purchase_count }) => (
            <tr key={chain}>
              <td>{present.find(({ key }) => key === chain)?.name ?? chain}</td>
              <td className="muted optional-column">{formatPurchases(purchase_count)}</td>
              <td className="number">{formatMoney(spent_cents)}</td>
              <td className="number">{total > 0 && formatShare(spent_cents / total)}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  )
}

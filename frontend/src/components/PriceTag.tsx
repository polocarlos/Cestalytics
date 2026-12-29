import type { ReactNode } from 'react'
import { formatMoney } from '../format'

interface PriceTagProps {
  name: ReactNode
  /** Sin precio, la etiqueta solo muestra el nombre y la nota. */
  cents: number | null
  /** Texto junto al precio, como «por kilo». */
  detail?: string
  children?: ReactNode
}

/** Etiqueta de precio como las del lineal: euros grandes y céntimos en alto. */
export function PriceTag({ name, cents, detail, children }: PriceTagProps) {
  return (
    <div className="price-tag">
      <div className="price-tag-name">{name}</div>
      {cents !== null && (
        <div className="price-tag-price">
          <BigPrice cents={cents} />
          {detail && <span className="price-tag-detail">{detail}</span>}
        </div>
      )}
      {children && <div className="price-tag-note">{children}</div>}
    </div>
  )
}

/** Precio con los euros grandes y los céntimos en alto. */
export function BigPrice({ cents }: { cents: number }) {
  const euros = Math.floor(cents / 100)
  const remainder = String(cents % 100).padStart(2, '0')
  return (
    <>
      <span className="visually-hidden">{formatMoney(cents)}</span>
      <span aria-hidden="true" className="big-price">
        {euros}
        <span className="big-price-cents">,{remainder} €</span>
      </span>
    </>
  )
}

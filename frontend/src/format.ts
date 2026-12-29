import type { ReceiptLine, Unit } from './api/types'

const LOCALE = 'es-ES'

const currencyFormat = new Intl.NumberFormat(LOCALE, {
  style: 'currency',
  currency: 'EUR',
  useGrouping: 'always',
})
const percentFormat = new Intl.NumberFormat(LOCALE, { style: 'percent', maximumFractionDigits: 1 })
const quantityFormat = new Intl.NumberFormat(LOCALE, { maximumFractionDigits: 3 })
const indexFormat = new Intl.NumberFormat(LOCALE, {
  minimumFractionDigits: 1,
  maximumFractionDigits: 1,
})
const dateFormat = new Intl.DateTimeFormat(LOCALE, {
  day: 'numeric',
  month: 'short',
  year: 'numeric',
})
const dateTimeFormat = new Intl.DateTimeFormat(LOCALE, { dateStyle: 'long', timeStyle: 'short' })
const monthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'long', year: 'numeric' })
const monthOfYearFormat = new Intl.DateTimeFormat(LOCALE, { month: 'short', year: 'numeric' })
const shortMonthFormat = new Intl.DateTimeFormat(LOCALE, { month: 'short', year: '2-digit' })

export const formatMoney = (cents: number) => currencyFormat.format(cents / 100)

/** Convierte una proporción, 0,253, en «25,3 %». */
export const formatShare = (share: number) => percentFormat.format(share)

/** Convierte 50,8 en «+50,8 %» y -43,4 en «−43,4 %». */
export const formatChange = (percent: number) =>
  `${percent > 0 ? '+' : percent < 0 ? '−' : ''}${formatShare(Math.abs(percent) / 100)}`

/** Convierte 102,58 en «102,6». */
export const formatIndex = (value: number) => indexFormat.format(value)

/** Convierte 750 en «7,5 %». */
export const formatVatRate = (basisPoints: number) => percentFormat.format(basisPoints / 10_000)

export const formatDate = (isoDate: string) => dateFormat.format(parseLocalDate(isoDate))
export const formatDateTime = (isoDate: string) => dateTimeFormat.format(parseLocalDate(isoDate))

/** Convierte una fecha en «nov 2026». */
export const formatMonthOfYear = (isoDate: string) =>
  monthOfYearFormat.format(parseLocalDate(isoDate))

/** Convierte «2026-11» en «noviembre de 2026». */
export const formatMonth = (month: string) => monthFormat.format(parseLocalDate(`${month}-01`))
/** Convierte «2026-11» en «nov 26». */
export const formatShortMonth = (month: string) =>
  shortMonthFormat.format(parseLocalDate(`${month}-01`))

export const formatPurchases = (count: number) => (count === 1 ? '1 compra' : `${count} compras`)

export const formatUnit = (unit: Unit) => (unit === 'kg' ? 'por kilo' : 'por unidad')

/** Describe la cantidad de una línea: «2 × 1,75 €» o «0,308 kg × 2,50 €/kg». */
export function formatQuantity(line: ReceiptLine): string {
  const quantity = quantityFormat.format(line.quantity_milli / 1000)
  const price = formatMoney(line.unit_price_cents)
  return line.unit === 'kg' ? `${quantity} kg × ${price}/kg` : `${quantity} × ${price}`
}

/**
 * Las fechas de los tickets no llevan zona horaria. Sin hora, el navegador las
 * tomaría como UTC y podrían cambiar de día.
 */
export function parseLocalDate(isoDate: string): Date {
  return new Date(isoDate.includes('T') ? isoDate : `${isoDate}T00:00:00`)
}

/** Devuelve la fecha local como «2026-11-03». */
export function toIsoDate(date: Date): string {
  const month = String(date.getMonth() + 1).padStart(2, '0')
  const day = String(date.getDate()).padStart(2, '0')
  return `${date.getFullYear()}-${month}-${day}`
}

/** Devuelve todos los meses entre dos dados, ambos incluidos. */
export function listMonths(first: string, last: string): string[] {
  const months: string[] = []
  const current = parseLocalDate(`${first}-01`)
  const end = parseLocalDate(`${last}-01`)
  while (current <= end) {
    months.push(toIsoDate(current).slice(0, 7))
    current.setMonth(current.getMonth() + 1)
  }
  return months
}

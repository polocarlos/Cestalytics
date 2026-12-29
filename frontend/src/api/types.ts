/** Formas de las respuestas de la API. El dinero va en céntimos y las cantidades, en milésimas. */

export type Unit = 'unit' | 'kg'
export type ValueSource = 'rule' | 'manual'
export type ReceiptStatus = 'ok' | 'needs_review' | 'accepted'
export type ImportStatus =
  'imported' | 'needs_review' | 'duplicate' | 'scanned' | 'not_recognized' | 'error'

/** Lo justo para reconocer un ticket recién subido. */
export interface ImportedReceipt {
  id: number
  chain: string
  purchased_at: string
  line_count: number
  total_cents: number
}

export interface ImportResult {
  file_name: string
  status: ImportStatus
  message: string
  /** Nulo si el fichero no contiene un ticket que se pueda leer. */
  receipt: ImportedReceipt | null
  unrecognized_lines: string[]
}

export interface Supermarket {
  key: string
  name: string
  has_catalog: boolean
  receipt_count: number
}

export interface Store {
  id: number
  /** Clave del supermercado. */
  chain: string
  /** Nombre corto. Lo dan los tickets que no traen dirección. */
  name: string | null
  /** Vacía si el ticket no la trae. */
  address: string
  postal_code: string
  city: string
}

/** Tienda con las compras del periodo elegido. */
export interface StoreActivity extends Store {
  lat: number | null
  lon: number | null
  location_source: 'nominatim' | 'approximate' | 'manual' | null
  purchase_count: number
  spent_cents: number
}

export interface ReceiptSummary {
  id: number
  kind: 'purchase' | 'refund'
  purchased_at: string
  total_cents: number
  status: ReceiptStatus
  review_reason: string | null
  store: Store
}

/** Ticket de la lista, con lo que se gastó en cada categoría. */
export interface ReceiptListItem extends ReceiptSummary {
  line_count: number
  categories: { category_id: number | null; spent_cents: number }[]
}

export interface ReceiptLine {
  product_id: number
  raw_name: string
  quantity_milli: number
  unit: Unit
  unit_price_cents: number
  unit_price_source: 'printed' | 'computed'
  amount_cents: number
  vat_rate_bp: number | null
  vat_source: 'proven' | 'inferred' | 'catalog' | null
}

export interface VatTotal {
  rate_bp: number
  base_cents: number
  tax_cents: number
}

export interface ReceiptDetail extends ReceiptSummary {
  receipt_number: string
  refund_of_number: string | null
  lines: ReceiptLine[]
  vat: VatTotal[]
  files: { file_name: string; imported_at: string }[]
}

export interface Category {
  id: number
  key: string
  name: string
  group_name: string
  is_essential: boolean
}

export interface Product {
  id: number
  chain: string
  display_name: string
  raw_names: string[]
  category_id: number | null
  category_source: ValueSource
  variable_weight: boolean
  variable_weight_source: ValueSource
  spent_cents: number
  receipt_count: number
  last_purchased_at: string
  prices: PricePoint[]
}

export interface PricePoint {
  receipt_id: number
  purchased_at: string
  unit: Unit
  price_cents: number
  /** Distingue formatos con el mismo nombre, como una lata y un paquete de seis. */
  format: number
}

export interface TypicalPrice {
  median_cents: number
  low_cents: number
  high_cents: number
  purchase_count: number
}

export interface ProductPrices {
  variable_weight: boolean
  points: PricePoint[]
  typical_price: TypicalPrice | null
  price_change: { percent: number; is_significant: boolean; group_size: number } | null
}

export interface Summary {
  spent_cents: number
  purchase_count: number
  average_purchase_cents: number | null
  needs_review_count: number
  months: { month: string; spent_cents: number; purchase_count: number }[]
  /** De mayor a menor gasto. */
  chains: { chain: string; spent_cents: number; purchase_count: number }[]
}

export interface CategorySpending {
  category_id: number | null
  name: string
  group_name: string
  is_essential: boolean
  spent_cents: number
  cents_by_month: Record<string, number>
}

export interface Essentials {
  essential_cents: number
  unclassified_cents: number
  spent_cents: number
  months: { month: string; essential_cents: number; spent_cents: number }[]
}

export interface ProductPriceChange {
  product_id: number
  display_name: string
  unit: Unit
  percent: number
  first_price_cents: number | null
  last_price_cents: number | null
  first_date: string
  last_date: string
}

/** Producto de la tienda online de Mercadona. */
export interface CatalogProduct {
  id: string
  name: string
  packaging: string | null
  price_cents: number
  /** Precio por «reference_unit»: kilo, litro, unidad… */
  reference_price_cents: number | null
  reference_unit: string | null
  size_milli: number | null
  size_unit: string | null
  pack_count: number | null
  /** Se vende al peso: el precio de la bandeja es orientativo. */
  is_approximate: boolean
  is_available: boolean
}

export interface CatalogStatus {
  published_at: string
  downloaded_at: string
  product_count: number
  matched_count: number
  pending_count: number
}

export interface PendingProduct {
  product_id: number
  candidates: CatalogProduct[]
}

export interface ProductMatch {
  product: CatalogProduct | null
  /** Nulo si no hay pareja clara ni decisión del usuario. */
  source: ValueSource | null
  candidates: CatalogProduct[]
}

export interface PriceIndex {
  /** El primer mes vale 100. «official» es nulo si el INE aún no lo ha publicado. */
  months: { month: string; personal: number; official: number | null; product_count: number }[]
  /** De los que más encarecen la cesta a los que más la abaratan. */
  products: IndexProduct[]
  spending_share: number
}

export interface IndexProduct {
  product_id: number
  display_name: string
  category_id: number | null
  percent: number
  /** Puntos que añade o quita al índice. */
  contribution: number
}

/** Una compra con su importe en cada mes. */
export interface TimeMachine {
  base_month: string
  months: string[]
  lines: TimeMachineLine[]
}

export interface TimeMachineLine {
  product_id: number
  display_name: string
  category_id: number | null
  quantity_milli: number
  unit: Unit
  amount_cents: number
  /** Uno por mes, en el mismo orden que «months». */
  amounts: { amount_cents: number; source: 'paid' | 'estimated' }[]
}

export interface Period {
  start: string | null
  end: string | null
}

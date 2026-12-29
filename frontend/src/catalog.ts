import type { CatalogProduct } from './api/types'
import { formatMoney } from './format'

const sizeFormat = new Intl.NumberFormat('es-ES', { maximumFractionDigits: 2 })

/** Convierte 6 unidades y 1,2 litros en «6 uds., 1,2 l», y 0,5 kilos en «500 g». */
export function describeSize(product: CatalogProduct): string {
  const parts = []
  if (product.pack_count !== null) parts.push(`${product.pack_count} uds.`)
  if (product.size_milli !== null && product.size_unit !== null && product.size_unit !== 'ud') {
    const isSmall = product.size_milli < 1000
    const smallUnit = { kg: 'g', l: 'ml' }[product.size_unit]
    parts.push(
      isSmall && smallUnit
        ? `${product.size_milli} ${smallUnit}`
        : `${sizeFormat.format(product.size_milli / 1000)} ${product.size_unit}`,
    )
  }
  const size = parts.join(', ')
  // «Pack-6» ya está dicho con las unidades.
  const repeatsCount = product.pack_count !== null && product.packaging?.startsWith('Pack-')
  if (!product.packaging || repeatsCount) return size
  return size ? `${product.packaging}, ${size}` : product.packaging
}

/** «2,60 €/kg», «0,05 € por lavado»… */
export function describeReferencePrice(product: CatalogProduct): string {
  if (product.reference_price_cents === null || product.reference_unit === null) return ''
  const units: Record<string, string> = { lv: 'lavado', dc: 'dosis', dz: 'docena' }
  const unit = units[product.reference_unit] ?? product.reference_unit
  return `${formatMoney(product.reference_price_cents)}/${unit}`
}

export const getStoreUrl = (product: CatalogProduct) =>
  `https://tienda.mercadona.es/product/${encodeURIComponent(product.id)}`

import { keepPreviousData, useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useContext } from 'react'
import { SupermarketContext } from '../supermarket'
import { request, requestJson } from './client'
import type {
  CatalogProduct,
  CatalogStatus,
  Category,
  CategorySpending,
  Essentials,
  ImportResult,
  Period,
  PendingProduct,
  PriceIndex,
  Product,
  ProductPriceChange,
  ProductMatch,
  ProductPrices,
  ReceiptDetail,
  ReceiptListItem,
  StoreActivity,
  Summary,
  Supermarket,
  TimeMachine,
  VatTotal,
} from './types'

/** Consulta limitada al periodo y al supermercado que se hayan elegido. */
function useFilteredQuery<Result>(path: string, period: Period) {
  const { chain } = useContext(SupermarketContext)
  const parameters = new URLSearchParams()
  if (period.start) parameters.set('start', period.start)
  if (period.end) parameters.set('end', period.end)
  if (chain) parameters.set('chain', chain)

  return useQuery({
    queryKey: [path, period.start, period.end, chain],
    queryFn: () => request<Result>(`${path}?${parameters}`),
    // Al cambiar el periodo se mantiene lo anterior hasta tener los datos nuevos.
    placeholderData: keepPreviousData,
  })
}

function useAnalysis<Result>(name: string, period: Period) {
  return useFilteredQuery<Result>(`/analytics/${name}`, period)
}

export const useStores = (period: Period) => useFilteredQuery<StoreActivity[]>('/stores', period)
export const useSummary = (period: Period) => useAnalysis<Summary>('summary', period)
export const useBasket = (period: Period) => useAnalysis<CategorySpending[]>('basket', period)
export const useEssentials = (period: Period) => useAnalysis<Essentials>('essentials', period)
export const useVat = (period: Period) => useAnalysis<VatTotal[]>('vat', period)
export const usePriceChanges = (period: Period) =>
  useAnalysis<ProductPriceChange[]>('price-changes', period)

/** La API las devuelve en el orden de las reglas; en pantalla van por orden alfabético. */
const sortByName = (categories: Category[]) =>
  categories.toSorted((a, b) => a.name.localeCompare(b.name, 'es'))

export function useSupermarkets() {
  return useQuery({
    queryKey: ['supermarkets'],
    queryFn: () => request<Supermarket[]>('/supermarkets'),
  })
}

export function useCategories() {
  return useQuery({
    queryKey: ['categories'],
    queryFn: () => request<Category[]>('/categories'),
    select: sortByName,
  })
}

/** Devuelve una función que da la clave de una categoría a partir de su número. */
export function useCategoryKeys() {
  const { data } = useCategories()
  const keys = new Map(data?.map((category) => [category.id, category.key]))
  return (categoryId: number | null) =>
    categoryId === null ? null : (keys.get(categoryId) ?? null)
}

export function useProducts() {
  return useQuery({ queryKey: ['products'], queryFn: () => request<Product[]>('/products') })
}

export function useProductPrices(productId: number) {
  return useQuery({
    queryKey: ['products', productId, 'prices'],
    queryFn: () => request<ProductPrices>(`/products/${productId}/prices`),
  })
}

/** Nulo si todavía no hay compras suficientes. */
export function usePriceIndex() {
  return useQuery({
    queryKey: ['prices', 'index'],
    queryFn: () => request<PriceIndex | null>('/prices/index'),
  })
}

/** Un ticket real o, con una semilla, productos al azar. */
export type TimeMachineSource = { receiptId: number } | { seed: number }

export function useTimeMachine(source: TimeMachineSource) {
  const path = 'seed' in source ? `sample?seed=${source.seed}` : `receipts/${source.receiptId}`
  return useQuery({
    queryKey: ['prices', path],
    queryFn: () => request<TimeMachine | null>(`/prices/${path}`),
  })
}

/** Nulo si el catálogo todavía no se ha descargado. */
export function useCatalog() {
  return useQuery({
    queryKey: ['catalog'],
    queryFn: () => request<CatalogStatus | null>('/catalog'),
  })
}

export function usePendingMatches() {
  return useQuery({
    queryKey: ['catalog', 'pending'],
    queryFn: () => request<PendingProduct[]>('/catalog/pending'),
  })
}

export function useCatalogSearch(text: string) {
  return useQuery({
    queryKey: ['catalog', 'search', text],
    queryFn: () => request<CatalogProduct[]>(`/catalog/search?q=${encodeURIComponent(text)}`),
    enabled: text.length >= 3,
    placeholderData: keepPreviousData,
  })
}

export function useProductMatch(productId: number) {
  return useQuery({
    queryKey: ['products', productId, 'catalog'],
    queryFn: () => request<ProductMatch>(`/products/${productId}/catalog`),
  })
}

export function useReceipts() {
  return useQuery({
    queryKey: ['receipts'],
    queryFn: () => request<ReceiptListItem[]>('/receipts'),
  })
}

export function useReceipt(receiptId: number) {
  return useQuery({
    queryKey: ['receipts', receiptId],
    queryFn: () => request<ReceiptDetail>(`/receipts/${receiptId}`),
  })
}

/** Casi cualquier cambio afecta a los análisis, así que se vuelve a pedir todo. */
function useChange<Variables, Result>(change: (variables: Variables) => Promise<Result>) {
  const queryClient = useQueryClient()
  return useMutation({
    mutationFn: change,
    onSuccess: () => queryClient.invalidateQueries(),
  })
}

export function useUploadFiles() {
  return useChange((files: File[]) => {
    const form = new FormData()
    for (const file of files) {
      form.append('files', file)
    }
    return request<ImportResult[]>('/imports', { method: 'POST', body: form })
  })
}

export interface ProductChanges {
  category_id?: number | null
  variable_weight?: boolean | null
}

export function useUpdateCatalog() {
  return useChange(() => request<CatalogStatus>('/catalog/update', { method: 'POST' }))
}

interface MatchChoice {
  productId: number
  /** Nulo si el producto no está en el catálogo. */
  catalogId: string | null
}

export function useChooseMatch() {
  return useChange(({ productId, catalogId }: MatchChoice) =>
    requestJson<ProductMatch>(`/products/${productId}/catalog`, 'PUT', { catalog_id: catalogId }),
  )
}

export function useResetMatch(productId: number) {
  return useChange(() =>
    request<ProductMatch>(`/products/${productId}/catalog`, { method: 'DELETE' }),
  )
}

export function useUpdateProduct(productId: number) {
  return useChange((changes: ProductChanges) =>
    requestJson<Product>(`/products/${productId}`, 'PATCH', changes),
  )
}

export function useMergeProduct(productId: number) {
  return useChange((sourceProductId: number) =>
    requestJson<Product>(`/products/${productId}/merge`, 'POST', {
      source_product_id: sourceProductId,
    }),
  )
}

export function useUnmergeProduct(productId: number) {
  return useChange((rawName: string) =>
    requestJson<Product>(`/products/${productId}/unmerge`, 'POST', { raw_name: rawName }),
  )
}

export function useUpdateCategory() {
  return useChange(({ id, isEssential }: { id: number; isEssential: boolean }) =>
    requestJson<Category>(`/categories/${id}`, 'PATCH', { is_essential: isEssential }),
  )
}

export function useGeocodeStore() {
  return useChange((storeId: number) =>
    request<StoreActivity>(`/stores/${storeId}/geocode`, { method: 'POST' }),
  )
}

interface StorePlacement {
  storeId: number
  position: { lat: number; lon: number }
}

export function usePlaceStore() {
  return useChange(({ storeId, position }: StorePlacement) =>
    requestJson<StoreActivity>(`/stores/${storeId}`, 'PATCH', position),
  )
}

export function useAcceptReceipt(receiptId: number) {
  return useChange(() =>
    request<ReceiptDetail>(`/receipts/${receiptId}/accept`, { method: 'POST' }),
  )
}

/** No refresca los datos: quien la usa debe salir antes de la pantalla del ticket borrado. */
export function useDeleteReceipt(receiptId: number) {
  return useMutation({
    mutationFn: () => request<undefined>(`/receipts/${receiptId}`, { method: 'DELETE' }),
  })
}

export function useVersion() {
  return useQuery({
    queryKey: ['version'],
    queryFn: async () => (await request<{ version: string }>('/health')).version,
  })
}

export function useRestoreBackup() {
  return useChange((file: File) => {
    const form = new FormData()
    form.append('file', file)
    return request<undefined>('/backup', { method: 'POST', body: form })
  })
}

export function useDeleteAllData() {
  return useChange(() => request<undefined>('/data', { method: 'DELETE' }))
}

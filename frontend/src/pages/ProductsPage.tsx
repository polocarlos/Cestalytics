import { Link, useSearchParams } from 'react-router'
import { useCategories, useProducts } from '../api/queries'
import type { Category, Product } from '../api/types'
import { EmptyState } from '../components/EmptyState'
import { PageTitle } from '../components/PageTitle'
import { QueryState } from '../components/QueryState'
import { formatDate, formatMoney } from '../format'

const WITHOUT_CATEGORY = 'ninguna'

export function ProductsPage() {
  const products = useProducts()
  const categories = useCategories()

  return (
    <QueryState query={products}>
      {(data) =>
        data.length === 0 ? (
          <EmptyState pageName="Productos" />
        ) : (
          <ProductList products={data} categories={categories.data ?? []} />
        )
      }
    </QueryState>
  )
}

function ProductList({ products, categories }: { products: Product[]; categories: Category[] }) {
  // Los filtros van en la dirección para poder enlazarlos desde otras pantallas.
  const [parameters, setParameters] = useSearchParams()
  const search = parameters.get('buscar') ?? ''
  const categoryFilter = parameters.get('categoria') ?? ''

  const changeFilter = (name: string, value: string) => {
    const updated = new URLSearchParams(parameters)
    if (value) updated.set(name, value)
    else updated.delete(name)
    setParameters(updated, { replace: true })
  }

  const categoryNames = new Map(categories.map((category) => [category.id, category.name]))
  const visible = products.filter(
    (product) => matchesSearch(product, search) && matchesCategory(product, categoryFilter),
  )

  return (
    <>
      <PageTitle name="Productos" />
      <div className="filters">
        <label>
          Buscar
          <input
            type="search"
            value={search}
            onChange={(event) => changeFilter('buscar', event.target.value)}
          />
        </label>
        <label>
          Categoría
          <select
            value={categoryFilter}
            onChange={(event) => changeFilter('categoria', event.target.value)}
          >
            <option value="">Todas</option>
            <option value={WITHOUT_CATEGORY}>Sin clasificar</option>
            {categories.map((category) => (
              <option key={category.id} value={category.id}>
                {category.name}
              </option>
            ))}
          </select>
        </label>
      </div>
      <p role="status" className="muted">
        {visible.length === 1 ? '1 producto' : `${visible.length} productos`}, de mayor a menor
        gasto
      </p>
      {visible.length > 0 && (
        <table>
          <thead>
            <tr>
              <th scope="col">Producto</th>
              <th scope="col" className="optional-column">
                Categoría
              </th>
              <th scope="col" className="number optional-column">
                Tickets
              </th>
              <th scope="col" className="optional-column">
                Última compra
              </th>
              <th scope="col" className="number">
                Gasto
              </th>
            </tr>
          </thead>
          <tbody>
            {visible.map((product) => (
              <tr key={product.id}>
                <td>
                  <Link to={`/productos/${product.id}`}>{product.display_name}</Link>
                </td>
                <td className="optional-column">
                  {product.category_id === null
                    ? 'Sin clasificar'
                    : categoryNames.get(product.category_id)}
                </td>
                <td className="number optional-column">{product.receipt_count}</td>
                <td className="optional-column">{formatDate(product.last_purchased_at)}</td>
                <td className="number">{formatMoney(product.spent_cents)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      )}
    </>
  )
}

function matchesSearch(product: Product, search: string): boolean {
  const wanted = normalize(search)
  return [product.display_name, ...product.raw_names].some((name) =>
    normalize(name).includes(wanted),
  )
}

/** Permite buscar «pina» y encontrar «Piña». */
function normalize(text: string): string {
  return text
    .normalize('NFD')
    .replace(/\p{Diacritic}/gu, '')
    .toLowerCase()
    .trim()
}

function matchesCategory(product: Product, filter: string): boolean {
  if (filter === '') return true
  if (filter === WITHOUT_CATEGORY) return product.category_id === null
  return String(product.category_id) === filter
}

import { Link } from 'react-router'
import {
  useCatalog,
  useCategoryKeys,
  useChooseMatch,
  usePendingMatches,
  useProducts,
  useUpdateCatalog,
} from '../api/queries'
import type { CatalogStatus, PendingProduct, Product } from '../api/types'
import { ActionError } from '../components/ActionError'
import { CatalogOptions } from '../components/CatalogOptions'
import { PageHeader } from '../components/PageHeader'
import { ProductIcon } from '../components/ProductIcon'
import { QueryState } from '../components/QueryState'
import { formatDate, formatMoney, formatUnit } from '../format'

/** Con más a la vez, la lista abruma. Al resolver uno aparece el siguiente. */
const VISIBLE_PRODUCTS = 8

export function CatalogPage() {
  const catalog = useCatalog()
  return (
    <QueryState query={catalog}>
      {(status) => (
        <>
          <PageHeader
            name="Catálogo"
            title="Catálogo de Mercadona"
            lead={
              status
                ? `${status.product_count} productos, publicados el ${formatDate(status.published_at)}. Los descargaste el ${formatDate(status.downloaded_at)}.`
                : 'Añade a tus productos su nombre completo, su formato y su precio actual.'
            }
          />
          <UpdatePanel status={status} />
          {status && <PendingMatches />}
        </>
      )}
    </QueryState>
  )
}

function UpdatePanel({ status }: { status: CatalogStatus | null }) {
  const update = useUpdateCatalog()
  return (
    <section className="panel">
      <h2>{status ? 'Actualizar' : 'Descargar el catálogo'}</h2>
      <div className="text-columns">
        <p>
          Se descarga entero desde Hugging Face, unos 9 MB, solo cuando pulsas el botón. Tus
          productos se buscan en este ordenador, así que nadie sabe qué compras.
        </p>
        <p>
          Lo publica cada lunes{' '}
          <a href="https://github.com/datania/mercadona-catalog" target="_blank" rel="noreferrer">
            datania
          </a>
          , un proyecto sin relación con Mercadona. Los precios son de la tienda online y pueden
          cambiar en la tuya.
        </p>
      </div>
      <div className="button-row">
        <button
          type="button"
          className={status ? 'button-secondary' : 'button'}
          disabled={update.isPending}
          onClick={() => update.mutate(undefined)}
        >
          {update.isPending ? 'Descargando…' : status ? 'Buscar una versión nueva' : 'Descargar'}
        </button>
      </div>
      <p role="status">
        {update.isPending && 'Puede tardar unos segundos.'}
        {update.isSuccess &&
          `Al día. ${update.data.matched_count} de tus productos tienen pareja en el catálogo.`}
      </p>
      <ActionError error={update.error} />
    </section>
  )
}

function PendingMatches() {
  const pending = usePendingMatches()
  const products = useProducts()
  const byId = new Map(products.data?.map((product) => [product.id, product]))

  return (
    <QueryState query={pending}>
      {(items) => {
        // Primero, los productos en los que más se gasta.
        const known = items
          .flatMap((item) => {
            const product = byId.get(item.product_id)
            return product ? [{ item, product }] : []
          })
          .sort((a, b) => b.product.spent_cents - a.product.spent_cents)
        return (
          <section className="panel">
            <h2>Productos por confirmar</h2>
            {known.length === 0 ? (
              <p>No queda ninguno. Puedes cambiar cualquier pareja desde la ficha del producto.</p>
            ) : (
              <>
                <p>
                  {known.length === 1 ? 'Queda 1 producto' : `Quedan ${known.length} productos`} con
                  un nombre parecido a varios del catálogo. Empiezan por los que más gasto suponen.
                </p>
                <ul className="pending-matches">
                  {known.slice(0, VISIBLE_PRODUCTS).map(({ item, product }) => (
                    <PendingMatch key={item.product_id} item={item} product={product} />
                  ))}
                </ul>
              </>
            )}
          </section>
        )
      }}
    </QueryState>
  )
}

function PendingMatch({ item, product }: { item: PendingProduct; product: Product }) {
  const choose = useChooseMatch()
  const getCategoryKey = useCategoryKeys()
  const latest = product.prices.at(-1)
  return (
    <li>
      <div className="with-icon">
        <ProductIcon
          categoryKey={getCategoryKey(product.category_id)}
          productName={product.display_name}
        />
        <div>
          <Link to={`/productos/${product.id}`}>{product.display_name}</Link>
          {latest && (
            <span className="row-detail">
              Pagaste {formatMoney(latest.price_cents)} {formatUnit(latest.unit)} el{' '}
              {formatDate(latest.purchased_at)}
            </span>
          )}
        </div>
      </div>
      <div>
        <CatalogOptions
          options={item.candidates}
          productName={product.display_name}
          isPending={choose.isPending}
          onChoose={(catalogId) => choose.mutate({ productId: product.id, catalogId })}
        />
        <button
          type="button"
          className="link-button"
          aria-label={`${product.display_name} no es ninguno`}
          disabled={choose.isPending}
          onClick={() => choose.mutate({ productId: product.id, catalogId: null })}
        >
          No es ninguno
        </button>
        <ActionError error={choose.error} />
      </div>
    </li>
  )
}

import { useState } from 'react'
import { Link } from 'react-router'
import {
  useCatalog,
  useCatalogSearch,
  useChooseMatch,
  useProductMatch,
  useResetMatch,
} from '../api/queries'
import type { CatalogProduct, Product, ProductMatch } from '../api/types'
import { describeReferencePrice, describeSize, getStoreUrl } from '../catalog'
import { formatChange, formatDate, formatMoney } from '../format'
import { ActionError } from './ActionError'
import { CatalogOptions } from './CatalogOptions'

/** Lo que dice el catálogo de Mercadona de un producto, y cómo corregirlo. */
export function CatalogPanel({ product }: { product: Product }) {
  const { data: catalog } = useCatalog()
  const { data: match } = useProductMatch(product.id)
  if (catalog === undefined || !match) return null

  return (
    <section className="panel">
      <h2>En el catálogo de Mercadona</h2>
      {catalog === null ? (
        <p>
          <Link to="/catalogo">Descarga el catálogo</Link> para ver aquí su nombre completo, su
          formato y su precio actual.
        </p>
      ) : (
        <>
          {match.product ? (
            <MatchedProduct product={product} match={match.product} date={catalog.published_at} />
          ) : (
            <p>
              {match.source === 'manual'
                ? 'Has indicado que no está en el catálogo.'
                : match.candidates.length > 0
                  ? 'Se parece a varios productos. ¿Cuál es?'
                  : 'No se ha encontrado. Puede que ya no se venda o que el ticket lo abrevie mucho.'}
            </p>
          )}
          {/* La clave cierra el buscador después de elegir. */}
          <ChangeMatch key={match.product?.id ?? 'none'} product={product} match={match} />
        </>
      )}
    </section>
  )
}

interface MatchedProductProps {
  product: Product
  match: CatalogProduct
  date: string
}

function MatchedProduct({ product, match, date }: MatchedProductProps) {
  const latest = product.prices.at(-1)
  // El precio de una bandeja depende de su peso: compararlo no diría nada.
  const isComparable = !product.variable_weight && !match.is_approximate && latest !== undefined
  const currentCents =
    latest?.unit === 'kg'
      ? match.reference_unit === 'kg'
        ? match.reference_price_cents
        : null
      : match.price_cents
  const percent =
    isComparable && currentCents !== null ? 100 * (currentCents / latest.price_cents - 1) : null

  return (
    <>
      <p className="lead">
        <strong>{match.name}</strong>
      </p>
      <dl className="facts">
        <div>
          <dt>Formato</dt>
          <dd>{describeSize(match) || 'Sin indicar'}</dd>
        </div>
        <div>
          <dt>Precio el {formatDate(date)}</dt>
          <dd>
            {match.is_approximate && '≈ '}
            {formatMoney(match.price_cents)}
          </dd>
        </div>
        {match.reference_price_cents !== null && (
          <div>
            <dt>Precio de referencia</dt>
            <dd>{describeReferencePrice(match)}</dd>
          </div>
        )}
        {percent !== null && latest && (
          <div>
            <dt>Desde tu última compra</dt>
            <dd className={percent > 0.5 ? 'price-up' : percent < -0.5 ? 'price-down' : undefined}>
              {Math.abs(percent) < 0.5 ? 'Igual' : formatChange(Math.round(percent * 10) / 10)}
            </dd>
          </div>
        )}
      </dl>
      {match.is_available ? (
        <p>
          <a href={getStoreUrl(match)} target="_blank" rel="noreferrer">
            Ver en la tienda de Mercadona
          </a>
        </p>
      ) : (
        <p className="muted">Ya no está en el catálogo. Los datos son los últimos conocidos.</p>
      )}
    </>
  )
}

function ChangeMatch({ product, match }: { product: Product; match: ProductMatch }) {
  const [search, setSearch] = useState('')
  const results = useCatalogSearch(search.trim())
  const choose = useChooseMatch()
  const reset = useResetMatch(product.id)
  const isPending = choose.isPending || reset.isPending
  const chooseOption = (catalogId: string | null) =>
    choose.mutate({ productId: product.id, catalogId })

  return (
    <>
      <CatalogOptions
        options={match.candidates}
        productName={product.display_name}
        isPending={isPending}
        onChoose={chooseOption}
      />
      <details>
        <summary>{match.product ? 'No es este producto' : 'Buscarlo por su nombre'}</summary>
        <div className="form-stack">
          <label>
            Buscar en el catálogo
            <input
              type="search"
              value={search}
              onChange={(event) => setSearch(event.target.value)}
            />
          </label>
        </div>
        {search.trim().length >= 3 && results.data && (
          <>
            <CatalogOptions
              options={results.data}
              productName={product.display_name}
              isPending={isPending}
              onChoose={chooseOption}
            />
            {results.data.length === 0 && <p role="status">Ningún producto coincide.</p>}
          </>
        )}
        <div className="button-row">
          {(match.product || match.source === null) && (
            <button
              type="button"
              className="button-secondary"
              disabled={isPending}
              onClick={() => chooseOption(null)}
            >
              No está en el catálogo
            </button>
          )}
          {match.source === 'manual' && (
            <button
              type="button"
              className="button-secondary"
              disabled={isPending}
              onClick={() => reset.mutate(undefined)}
            >
              Volver a la pareja automática
            </button>
          )}
        </div>
      </details>
      <ActionError error={choose.error ?? reset.error} />
    </>
  )
}

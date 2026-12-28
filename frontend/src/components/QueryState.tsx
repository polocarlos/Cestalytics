import type { UseQueryResult } from '@tanstack/react-query'
import type { ReactNode } from 'react'

interface QueryStateProps<Data> {
  query: UseQueryResult<Data>
  children: (data: Data) => ReactNode
}

/** Muestra la carga, el error o el contenido de una consulta. */
export function QueryState<Data>({ query, children }: QueryStateProps<Data>) {
  if (query.data !== undefined) {
    return (
      <div className={query.isPlaceholderData ? 'refreshing' : undefined}>
        {children(query.data)}
      </div>
    )
  }
  if (query.isError) {
    return (
      <div className="notice notice-error" role="alert">
        <p>{query.error.message}</p>
        <button type="button" className="button-secondary" onClick={() => void query.refetch()}>
          Reintentar
        </button>
      </div>
    )
  }
  return (
    <p role="status" className="muted">
      Cargando…
    </p>
  )
}

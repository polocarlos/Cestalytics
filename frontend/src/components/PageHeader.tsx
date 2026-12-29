import type { ReactNode } from 'react'
import { PageTitle } from './PageTitle'

interface PageHeaderProps {
  /** Nombre de la pantalla en la pestaña del navegador. */
  name: string
  /** Título visible, si no es el nombre. */
  title?: ReactNode
  /** Texto bajo el título. */
  lead?: ReactNode
  /** Filtros o acciones, junto al título. */
  controls?: ReactNode
  /** Contenido a la derecha, como un gráfico. */
  children?: ReactNode
}

/** Franja azul que continúa la cabecera y presenta la pantalla. */
export function PageHeader({ name, title, lead, controls, children }: PageHeaderProps) {
  return (
    <div className={children ? 'page-header page-header-split' : 'page-header'}>
      <div className="page-header-text">
        <PageTitle name={name}>{title}</PageTitle>
        {lead && <div className="page-header-lead">{lead}</div>}
        {controls}
      </div>
      {children}
    </div>
  )
}

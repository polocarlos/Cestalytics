import { Link } from 'react-router'
import { isDemo } from '../demo'
import { EnterDemoButton } from './DemoControls'
import { PageTitle } from './PageTitle'

/** Pantalla de quien todavía no ha subido nada. */
export function EmptyState({ pageName }: { pageName: string }) {
  return (
    <div className="empty-state">
      <PageTitle name={pageName}>Sube tus tickets y mira en qué se va la compra</PageTitle>
      <p>
        Cestalytics lee los tickets digitales de Mercadona en PDF y te enseña cuánto gastas, en qué
        y cómo cambian los precios.
      </p>
      <div className="button-row">
        <Link to="/subir" className="button">
          Subir tickets
        </Link>
        {!isDemo && <EnterDemoButton className="button-secondary" />}
      </div>
    </div>
  )
}

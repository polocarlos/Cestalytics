import { Link } from 'react-router'
import { isDemo } from '../demo'
import { EnterDemoButton } from './DemoControls'
import { PageHeader } from './PageHeader'
import { ShelfProduct } from './PriceShelf'

const SHELF = ['bread', 'milk_eggs', 'fruit_vegetables', 'oil', 'fish', 'cleaning_home']

/** Pantalla de quien todavía no ha subido nada. */
export function EmptyState({ pageName }: { pageName: string }) {
  return (
    <>
      <PageHeader
        name={pageName}
        title="Sube tus tickets y mira en qué se va la compra"
        lead="Cestalytics lee los tickets digitales de Mercadona en PDF y te enseña cuánto gastas, en qué y cómo cambian los precios."
        controls={
          <div className="button-row">
            <Link to="/subir" className="button">
              Subir tickets
            </Link>
            {!isDemo && <EnterDemoButton className="button-secondary" />}
          </div>
        }
      />
      <div className="empty-shelf" aria-hidden="true">
        {SHELF.map((categoryKey) => (
          <ShelfProduct key={categoryKey} categoryKey={categoryKey} productName="" />
        ))}
      </div>
    </>
  )
}

import { Link } from 'react-router'
import { isDemo } from '../demo'
import { EnterDemoButton } from './DemoControls'
import { PageHeader } from './PageHeader'
import { ProductIcon } from './ProductIcon'

const SAMPLE_CATEGORIES = ['bread', 'milk_eggs', 'fruit_vegetables', 'oil', 'fish', 'cleaning_home']

/** Pantalla de quien todavía no ha subido nada. */
export function EmptyState({ pageName }: { pageName: string }) {
  return (
    <>
      <PageHeader
        name={pageName}
        title="Sube tus tickets y mira en qué se va la compra"
        lead="Cestalytics lee los tickets digitales de Mercadona y Consum en PDF y te enseña cuánto gastas, en qué y cómo cambian los precios."
        controls={
          <div className="button-row">
            <Link to="/subir" className="button">
              Subir tickets
            </Link>
            {!isDemo && <EnterDemoButton className="button-secondary" />}
          </div>
        }
      />
      <div className="empty-icons" aria-hidden="true">
        {SAMPLE_CATEGORIES.map((categoryKey) => (
          <ProductIcon key={categoryKey} categoryKey={categoryKey} />
        ))}
      </div>
    </>
  )
}

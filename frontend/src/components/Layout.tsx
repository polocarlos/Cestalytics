import { useEffect, useRef } from 'react'
import { isDemo } from '../demo'
import { isPublicDemo } from '../publicDemo'
import { DemoBanner, EnterDemoButton } from './DemoControls'
import { LocalOnly } from './LocalOnly'
import { Link, Outlet, useLocation } from 'react-router'

interface Section {
  path: string
  label: string
  /** Otra pantalla que también pertenece a la sección. */
  includes?: string
}

const SECTIONS: Section[] = [
  { path: '/', label: 'Resumen' },
  // El catálogo no tiene pestaña propia: se llega desde Productos.
  { path: '/productos', label: 'Productos', includes: '/catalogo' },
  { path: '/cesta', label: 'Cesta' },
  { path: '/precios', label: 'Precios' },
  { path: '/mapa', label: 'Mapa' },
  { path: '/tickets', label: 'Tickets' },
]

export function Layout() {
  const { pathname } = useLocation()
  const mainRef = useRef<HTMLElement>(null)
  const previousPath = useRef(pathname)

  // Al cambiar de pantalla, el foco va al contenido. Así, quien usa teclado o
  // lector de pantalla no vuelve a recorrer el menú.
  useEffect(() => {
    if (previousPath.current !== pathname) {
      previousPath.current = pathname
      mainRef.current?.focus({ preventScroll: true })
      window.scrollTo(0, 0)
    }
  }, [pathname])

  return (
    <>
      <DemoBanner />
      <header className="site-header">
        <div className="site-header-content">
          <Link to="/" className="brand">
            Cestalytics
          </Link>
          <nav aria-label="Principal">
            {SECTIONS.map((section) => (
              <Link
                key={section.path}
                to={section.path}
                aria-current={isInSection(pathname, section) ? 'page' : undefined}
              >
                {section.label}
              </Link>
            ))}
          </nav>
          <Link to="/subir" className="button upload-link">
            {isPublicDemo ? 'Usar con mis tickets' : 'Subir tickets'}
          </Link>
        </div>
      </header>
      <main ref={mainRef} tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <p>
          {isPublicDemo
            ? 'Tiendas, compras y precios inventados.'
            : 'Tus datos se quedan en este ordenador.'}{' '}
          Proyecto independiente, sin relación con los supermercados.
        </p>
        <div className="footer-links">
          <LocalOnly>
            <Link to="/datos">Tus datos y copia de seguridad</Link>
          </LocalOnly>
          {!isDemo && <EnterDemoButton className="link-button" />}
        </div>
      </footer>
    </>
  )
}

/** La ficha de un producto, «/productos/12», también es de la sección Productos. */
function isInSection(pathname: string, { path, includes }: Section): boolean {
  if (path === '/') return pathname === '/'
  return pathname === includes || pathname === path || pathname.startsWith(`${path}/`)
}

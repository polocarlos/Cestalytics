import { useEffect, useRef } from 'react'
import { isDemo } from '../demo'
import { DemoBanner, EnterDemoButton } from './DemoControls'
import { Link, NavLink, Outlet, useLocation } from 'react-router'

const SECTIONS = [
  { path: '/', label: 'Resumen' },
  { path: '/productos', label: 'Productos' },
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
            {SECTIONS.map(({ path, label }) => (
              <NavLink key={path} to={path} end={path === '/'}>
                {label}
              </NavLink>
            ))}
          </nav>
          <Link to="/subir" className="button upload-link">
            Subir tickets
          </Link>
        </div>
      </header>
      <main ref={mainRef} tabIndex={-1}>
        <Outlet />
      </main>
      <footer className="site-footer">
        <p>
          Tus datos se quedan en este ordenador. Proyecto independiente, sin relación con Mercadona.
        </p>
        {!isDemo && <EnterDemoButton className="link-button" />}
      </footer>
    </>
  )
}

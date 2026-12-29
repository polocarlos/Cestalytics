import { useState } from 'react'
import { createHashRouter, Link, RouterProvider } from 'react-router'
import { Layout } from './components/Layout'
import { SupermarketProvider } from './components/SupermarketProvider'
import { isPublicDemo } from './publicDemo'
import { PageHeader } from './components/PageHeader'
import { BasketPage } from './pages/BasketPage'
import { CatalogPage } from './pages/CatalogPage'
import { DataPage } from './pages/DataPage'
import { InstallPage } from './pages/InstallPage'
import { MapPage } from './pages/MapPage'
import { PricesPage } from './pages/PricesPage'
import { ProductPage } from './pages/ProductPage'
import { ProductsPage } from './pages/ProductsPage'
import { ReceiptsPage } from './pages/ReceiptsPage'
import { SummaryPage } from './pages/SummaryPage'
import { UploadPage } from './pages/UploadPage'
import { ALL_TIME, PeriodContext, type PeriodSelection } from './period'

// Las rutas van tras «#», así que el servidor solo tiene que entregar una página.
const router = createHashRouter([
  {
    element: <Layout />,
    children: [
      { path: '/', element: <SummaryPage /> },
      { path: '/productos', element: <ProductsPage /> },
      { path: '/productos/:productId', element: <ProductPage /> },
      // Pantallas que solo tienen sentido si hay un servidor detrás.
      ...(isPublicDemo
        ? []
        : [
            { path: '/catalogo', element: <CatalogPage /> },
            { path: '/datos', element: <DataPage /> },
          ]),
      { path: '/cesta', element: <BasketPage /> },
      { path: '/precios', element: <PricesPage /> },
      { path: '/mapa', element: <MapPage /> },
      { path: '/tickets', element: <ReceiptsPage /> },
      { path: '/tickets/:receiptId', element: <ReceiptsPage /> },
      { path: '/subir', element: isPublicDemo ? <InstallPage /> : <UploadPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])

export function App() {
  const [selection, setSelection] = useState<PeriodSelection>(ALL_TIME)
  return (
    <PeriodContext value={{ selection, setSelection }}>
      <SupermarketProvider>
        <RouterProvider router={router} />
      </SupermarketProvider>
    </PeriodContext>
  )
}

function NotFoundPage() {
  return (
    <PageHeader
      name="Página no encontrada"
      title="Esta página no existe"
      lead={<Link to="/">Ir al resumen</Link>}
    />
  )
}

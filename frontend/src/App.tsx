import { useState } from 'react'
import { createHashRouter, Link, RouterProvider } from 'react-router'
import { Layout } from './components/Layout'
import { PageTitle } from './components/PageTitle'
import { BasketPage } from './pages/BasketPage'
import { MapPage } from './pages/MapPage'
import { ProductPage } from './pages/ProductPage'
import { ProductsPage } from './pages/ProductsPage'
import { ReceiptPage } from './pages/ReceiptPage'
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
      { path: '/cesta', element: <BasketPage /> },
      { path: '/mapa', element: <MapPage /> },
      { path: '/tickets', element: <ReceiptsPage /> },
      { path: '/tickets/:receiptId', element: <ReceiptPage /> },
      { path: '/subir', element: <UploadPage /> },
      { path: '*', element: <NotFoundPage /> },
    ],
  },
])

export function App() {
  const [selection, setSelection] = useState<PeriodSelection>(ALL_TIME)
  return (
    <PeriodContext value={{ selection, setSelection }}>
      <RouterProvider router={router} />
    </PeriodContext>
  )
}

function NotFoundPage() {
  return (
    <>
      <PageTitle name="Página no encontrada">Esta página no existe</PageTitle>
      <Link to="/">Ir al resumen</Link>
    </>
  )
}

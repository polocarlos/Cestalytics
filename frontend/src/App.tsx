import { useEffect, useState } from 'react'
import { isApiAvailable } from './api/health'

type ApiStatus = 'checking' | 'available' | 'unavailable'

const STATUS_MESSAGES: Record<ApiStatus, string> = {
  checking: 'Conectando…',
  available: 'La aplicación está en marcha. Pronto podrás subir tus tickets aquí.',
  unavailable: 'La aplicación no responde. Reinicia el contenedor y recarga esta página.',
}

export function App() {
  const [apiStatus, setApiStatus] = useState<ApiStatus>('checking')

  useEffect(() => {
    void isApiAvailable().then((available) => {
      setApiStatus(available ? 'available' : 'unavailable')
    })
  }, [])

  return (
    <main className="welcome">
      <h1>Cestalytics</h1>
      <p>En qué se va el dinero de la compra y cómo cambian los precios.</p>
      <p role="status" className="welcome-status">
        {STATUS_MESSAGES[apiStatus]}
      </p>
    </main>
  )
}

// «standard» incluye los ejes de grosor y anchura de Archivo.
import '@fontsource-variable/archivo/standard.css'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { App } from './App'
import './styles/tokens.css'
import './styles/base.css'
import './styles/components.css'

const rootElement = document.getElementById('root')
if (!rootElement) {
  throw new Error('Falta el elemento #root en index.html')
}

// Los datos solo cambian desde esta app: no hace falta pedirlos otra vez al
// volver a la ventana.
const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: Infinity, refetchOnWindowFocus: false, retry: 1 } },
})

createRoot(rootElement).render(
  <StrictMode>
    <QueryClientProvider client={queryClient}>
      <App />
    </QueryClientProvider>
  </StrictMode>,
)

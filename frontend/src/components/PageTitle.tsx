import { type ReactNode, useEffect } from 'react'

interface PageTitleProps {
  /** Nombre de la pantalla en la pestaña del navegador. */
  name: string
  children?: ReactNode
}

export function PageTitle({ name, children }: PageTitleProps) {
  useEffect(() => {
    document.title = `${name} | Cestalytics`
  }, [name])

  return <h1>{children ?? name}</h1>
}

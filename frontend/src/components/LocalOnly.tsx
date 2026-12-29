import type { ReactNode } from 'react'
import { isPublicDemo } from '../publicDemo'

/** Oculta en la demo pública lo que necesita un servidor: guardar, borrar o subir. */
export function LocalOnly({ children }: { children: ReactNode }) {
  return isPublicDemo ? null : children
}

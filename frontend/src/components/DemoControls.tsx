import { useMutation } from '@tanstack/react-query'
import { enterDemo, isDemo, leaveDemo } from '../demo'
import { ActionError } from './ActionError'

interface EnterDemoButtonProps {
  className: string
}

export function EnterDemoButton({ className }: EnterDemoButtonProps) {
  const enter = useMutation({ mutationFn: enterDemo })
  return (
    <>
      <button
        type="button"
        className={className}
        disabled={enter.isPending}
        onClick={() => enter.mutate()}
      >
        {enter.isPending ? 'Preparando los datos…' : 'Probar con datos de ejemplo'}
      </button>
      <ActionError error={enter.error} />
    </>
  )
}

/** Aviso fijo para que nadie confunda la demo con sus propios datos. */
export function DemoBanner() {
  if (!isDemo) return null
  return (
    <div className="demo-banner">
      <p>Estás viendo tickets inventados. Tus datos no se mezclan con ellos.</p>
      <button type="button" className="link-button" onClick={leaveDemo}>
        Salir de la demo
      </button>
    </div>
  )
}

import { type ReactNode, useId, useRef } from 'react'

interface ConfirmButtonProps {
  /** Texto del botón y de la acción que se confirma. */
  label: string
  question: string
  children: ReactNode
  isPending: boolean
  onConfirm: () => void
}

/** Botón para acciones que no se pueden deshacer: pregunta antes de hacerlas. */
export function ConfirmButton(props: ConfirmButtonProps) {
  const { label, question, children, isPending, onConfirm } = props
  const dialogRef = useRef<HTMLDialogElement>(null)
  const titleId = useId()

  return (
    <>
      <button
        type="button"
        className="button-danger"
        disabled={isPending}
        onClick={() => dialogRef.current?.showModal()}
      >
        {label}
      </button>
      <dialog ref={dialogRef} aria-labelledby={titleId}>
        <h2 id={titleId}>{question}</h2>
        <p>{children}</p>
        {/* Cerrar con «method=dialog» devuelve el foco al botón que lo abrió. */}
        <form method="dialog" className="dialog-actions">
          <button className="button-secondary">Cancelar</button>
          <button className="button-danger" onClick={onConfirm}>
            {label}
          </button>
        </form>
      </dialog>
    </>
  )
}

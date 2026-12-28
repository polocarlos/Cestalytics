/** Mensaje de una acción que ha fallado. No ocupa espacio si no hay error. */
export function ActionError({ error }: { error: Error | null }) {
  return error ? (
    <p className="error-text" role="alert">
      {error.message}
    </p>
  ) : null
}

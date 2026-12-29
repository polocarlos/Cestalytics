import { type DragEvent, useState } from 'react'
import { Link } from 'react-router'
import { useUploadFiles } from '../api/queries'
import type { ImportResult } from '../api/types'
import { ActionError } from '../components/ActionError'
import { UploadResults } from '../components/UploadResults'
import { isDemo } from '../demo'
import { PageHeader } from '../components/PageHeader'

/** Se envían por partes para poder mostrar el avance. */
const FILES_PER_REQUEST = 25

export function UploadPage() {
  const upload = useUploadFiles()
  const [results, setResults] = useState<ImportResult[]>([])
  const [pendingCount, setPendingCount] = useState(0)
  const isUploading = pendingCount > 0

  const uploadFiles = async (files: File[]) => {
    if (files.length === 0 || isUploading) return
    setResults([])
    setPendingCount(files.length)
    try {
      for (let start = 0; start < files.length; start += FILES_PER_REQUEST) {
        const batch = files.slice(start, start + FILES_PER_REQUEST)
        const batchResults = await upload.mutateAsync(batch)
        setResults((previous) => [...previous, ...batchResults])
        setPendingCount(files.length - start - batch.length)
      }
    } catch {
      // «upload.error» ya contiene el mensaje. Los tickets anteriores quedan importados.
      setPendingCount(0)
    }
  }

  return (
    <>
      <PageHeader
        name="Subir tickets"
        lead="Elige los PDF de tus tickets digitales de Mercadona o Consum. No se guardan: solo se conservan los datos de la compra, sin los de la tarjeta ni los de socio."
      />
      {isDemo && <ExampleFiles />}
      <DropArea isDisabled={isUploading} onFiles={(files) => void uploadFiles(files)} />
      <p role="status">{describeProgress(results, pendingCount)}</p>
      <ActionError error={upload.error} />
      {results.length > 0 && (
        <>
          <UploadResults results={results} />
          <Link to="/" className="button upload-next">
            Ver el resumen
          </Link>
        </>
      )}
    </>
  )
}

function ExampleFiles() {
  return (
    <p>
      Para probar la subida, descarga estos tickets inventados:{' '}
      {[1, 2, 3].map((number) => (
        <a
          key={number}
          className="example-file"
          href={`/ejemplos/ticket-de-ejemplo-${number}.pdf`}
          download
        >
          Ejemplo {number}
        </a>
      ))}
    </p>
  )
}

function DropArea(props: { isDisabled: boolean; onFiles: (files: File[]) => void }) {
  const [isDragging, setIsDragging] = useState(false)

  const handleDrop = (event: DragEvent) => {
    event.preventDefault()
    setIsDragging(false)
    props.onFiles([...event.dataTransfer.files])
  }

  return (
    <label
      className={isDragging ? 'drop-area drop-area-active' : 'drop-area'}
      onDragOver={(event) => {
        event.preventDefault()
        setIsDragging(true)
      }}
      onDragLeave={() => setIsDragging(false)}
      onDrop={handleDrop}
    >
      <span className="drop-area-title">Elige los PDF o arrástralos aquí</span>
      <span className="muted">
        Puedes subir todos a la vez. Los repetidos no cuentan dos veces.
      </span>
      <input
        type="file"
        multiple
        accept="application/pdf,.pdf"
        disabled={props.isDisabled}
        onChange={(event) => {
          props.onFiles([...(event.target.files ?? [])])
          // Permite volver a elegir el mismo fichero.
          event.target.value = ''
        }}
      />
    </label>
  )
}

function describeProgress(results: ImportResult[], pendingCount: number): string {
  if (pendingCount > 0) return `Leyendo tickets. Quedan ${pendingCount}.`
  if (results.length === 0) return ''
  const imported = results.filter(
    ({ status }) => status === 'imported' || status === 'needs_review',
  ).length
  return imported === 1
    ? `Se ha importado 1 ticket de ${results.length}.`
    : `Se han importado ${imported} tickets de ${results.length}.`
}

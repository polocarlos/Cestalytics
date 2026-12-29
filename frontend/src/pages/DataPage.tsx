import { useRef, useState } from 'react'
import { useDeleteAllData, useRestoreBackup, useVersion } from '../api/queries'
import { ActionError } from '../components/ActionError'
import { ConfirmButton } from '../components/ConfirmButton'
import { PageHeader } from '../components/PageHeader'
import { API_BASE, isDemo } from '../demo'

/** Copia de seguridad, exportación y borrado. */
export function DataPage() {
  const { data: version } = useVersion()
  return (
    <>
      <PageHeader
        name="Tus datos"
        lead={
          <>
            Están solo en este ordenador. Haz una copia de vez en cuando.
            {version && ` Versión de Cestalytics: ${version}.`}
          </>
        }
      />
      {/* La demo se crea de nuevo cada vez: guardar o recuperar copias confundiría. */}
      {!isDemo && (
        <>
          <BackupPanel />
          <RestorePanel />
        </>
      )}
      <ExportPanel />
      <DeletePanel />
    </>
  )
}

function BackupPanel() {
  return (
    <section className="panel">
      <h2>Copia de seguridad</h2>
      <p>
        Un solo fichero con tus tickets, tus correcciones y la posición de tus tiendas. No está
        cifrado: guárdalo donde solo tú puedas abrirlo.
      </p>
      <div className="button-row">
        <a className="button" href={`${API_BASE}/backup`} download>
          Guardar una copia
        </a>
      </div>
    </section>
  )
}

function RestorePanel() {
  const restore = useRestoreBackup()
  const [file, setFile] = useState<File | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const restoreFile = () => {
    if (!file) return
    restore.mutate(file, {
      onSuccess: () => {
        setFile(null)
        if (inputRef.current) inputRef.current.value = ''
      },
    })
  }

  return (
    <section className="panel">
      <h2>Recuperar una copia</h2>
      <label className="file-field">
        Fichero de la copia
        <input
          ref={inputRef}
          type="file"
          accept=".db"
          onChange={(event) => {
            restore.reset()
            setFile(event.target.files?.[0] ?? null)
          }}
        />
      </label>
      {file && (
        <ConfirmButton
          label="Recuperar la copia"
          question="¿Sustituir todos tus datos?"
          isPending={restore.isPending}
          onConfirm={restoreFile}
        >
          Lo que hay ahora se cambiará por el contenido de «{file.name}». Si quieres conservarlo,
          guarda antes una copia.
        </ConfirmButton>
      )}
      <p role="status">{restore.isSuccess && 'Copia recuperada.'}</p>
      <ActionError error={restore.error} />
    </section>
  )
}

function ExportPanel() {
  return (
    <section className="panel">
      <h2>Exportar a una hoja de cálculo</h2>
      <p>
        El fichero CSV se abre con Excel y tiene una fila por producto de cada ticket. No sirve para
        recuperar tus datos: para eso está la copia de seguridad.
      </p>
      <div className="button-row">
        <a className="button-secondary" href={`${API_BASE}/export.csv`} download>
          Exportar a CSV
        </a>
      </div>
    </section>
  )
}

function DeletePanel() {
  const deleteAllData = useDeleteAllData()
  return (
    <section className="panel">
      <h2>Empezar de cero</h2>
      <div className="button-row">
        <ConfirmButton
          label="Borrar todos los datos"
          question="¿Borrar todos los datos?"
          isPending={deleteAllData.isPending}
          onConfirm={() => deleteAllData.mutate(undefined)}
        >
          Se borrarán los tickets, las tiendas, el catálogo y tus correcciones. No se puede
          deshacer, pero podrás volver a subir los PDF.
        </ConfirmButton>
      </div>
      <p role="status">{deleteAllData.isSuccess && 'Datos borrados.'}</p>
      <ActionError error={deleteAllData.error} />
    </section>
  )
}

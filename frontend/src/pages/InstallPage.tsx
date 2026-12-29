import { PageHeader } from '../components/PageHeader'
import { REPOSITORY_URL } from '../publicDemo'

/** En la demo pública ocupa el lugar de «Subir tickets»: aquí no se admiten ficheros. */
export function InstallPage() {
  return (
    <>
      <PageHeader
        name="Usar con mis tickets"
        title="Úsala con tus tickets, en tu ordenador"
        lead="Esta demo no admite ficheros. Tus tickets dicen dónde y qué compras, así que Cestalytics solo los lee en tu propio equipo."
        controls={
          <div className="button-row">
            <a className="button" href={`${REPOSITORY_URL}/releases/latest`}>
              Descargar Cestalytics
            </a>
            <a
              className="button-secondary"
              href={`${REPOSITORY_URL}/blob/main/docs/instalacion.md`}
            >
              Guía de instalación
            </a>
          </div>
        }
      />
      <section className="panel">
        <h2>En tres pasos</h2>
        <ol>
          <li>Instala Docker Desktop, gratuito para uso personal.</li>
          <li>Descarga Cestalytics y descomprime la carpeta.</li>
          <li>
            En Windows, haz doble clic en «Abrir Cestalytics». En Mac y Linux, la guía explica la
            orden equivalente.
          </li>
        </ol>
        <p>Necesitarás tus tickets digitales en PDF, de Mercadona o de Consum.</p>
      </section>
    </>
  )
}

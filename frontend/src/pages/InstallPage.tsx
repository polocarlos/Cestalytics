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
            <a className="button" href={REPOSITORY_URL}>
              Ver cómo instalarla
            </a>
          </div>
        }
      />
      <section className="panel">
        <h2>Qué necesitas</h2>
        <ol>
          <li>Docker, gratuito para uso personal.</li>
          <li>Los tickets digitales en PDF que Mercadona envía por correo.</li>
          <li>Unos minutos: se instala con una sola orden.</li>
        </ol>
        <p>Allí también podrás corregir categorías, unir productos y exportar tus datos.</p>
      </section>
    </>
  )
}

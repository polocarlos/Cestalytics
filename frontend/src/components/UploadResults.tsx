import { useContext } from 'react'
import { Link } from 'react-router'
import type { ImportedReceipt, ImportResult, ImportStatus } from '../api/types'
import { formatDate, formatMoney } from '../format'
import { SupermarketContext } from '../supermarket'

/** Resultados que piden hacer algo, del más al menos grave. */
const PROBLEMS: { status: ImportStatus; label: string; className: string }[] = [
  { status: 'error', label: 'Error', className: 'tag-error' },
  { status: 'not_recognized', label: 'No reconocido', className: 'tag-error' },
  { status: 'scanned', label: 'Escaneado', className: 'tag-error' },
  { status: 'needs_review', label: 'Por revisar', className: 'tag-warning' },
]

/** Resultado de una subida: primero los problemas, después los tickets importados. */
export function UploadResults({ results }: { results: ImportResult[] }) {
  const problems = PROBLEMS.flatMap(({ status }) =>
    results.filter((result) => result.status === status),
  )
  const imported = results.flatMap(({ status, receipt }) =>
    status === 'imported' && receipt ? [receipt] : [],
  )
  const duplicates = results.filter(({ status }) => status === 'duplicate')

  return (
    <>
      {problems.length > 0 && <ProblemList problems={problems} />}
      {imported.length > 0 && <ImportedTable receipts={imported} />}
      {duplicates.length > 0 && <DuplicateList duplicates={duplicates} />}
    </>
  )
}

function ProblemList({ problems }: { problems: ImportResult[] }) {
  return (
    <section className="panel">
      <h2>Necesitan tu atención</h2>
      <ul className="upload-problems">
        {problems.map((result, index) => (
          <Problem key={index} result={result} />
        ))}
      </ul>
    </section>
  )
}

function Problem({ result }: { result: ImportResult }) {
  const problem = PROBLEMS.find(({ status }) => status === result.status)
  return (
    <li>
      <p>
        {result.receipt ? (
          <Link to={`/tickets/${result.receipt.id}`}>{result.file_name}</Link>
        ) : (
          <strong>{result.file_name}</strong>
        )}
        <span className={`tag ${problem?.className ?? ''}`}>{problem?.label}</span>
      </p>
      <p>{result.message}</p>
      {result.unrecognized_lines.length > 0 && (
        <ul className="raw-name">
          {result.unrecognized_lines.map((line, index) => (
            <li key={index}>{line}</li>
          ))}
        </ul>
      )}
    </li>
  )
}

function ImportedTable({ receipts }: { receipts: ImportedReceipt[] }) {
  const { present } = useContext(SupermarketContext)
  const newestFirst = receipts.toSorted((a, b) => b.purchased_at.localeCompare(a.purchased_at))
  return (
    <section className="panel">
      <h2 id="imported-title">Importados</h2>
      {/* Con muchos tickets, la tabla tiene su propio desplazamiento. */}
      <div className="table-scroll" tabIndex={0} role="region" aria-labelledby="imported-title">
        <table>
          <thead>
            <tr>
              <th scope="col">Fecha</th>
              <th scope="col">Supermercado</th>
              <th scope="col" className="number optional-column">
                Productos
              </th>
              <th scope="col" className="number">
                Total
              </th>
            </tr>
          </thead>
          <tbody>
            {newestFirst.map((receipt) => (
              <tr key={receipt.id}>
                <td>
                  <Link to={`/tickets/${receipt.id}`}>{formatDate(receipt.purchased_at)}</Link>
                </td>
                <td>{present.find(({ key }) => key === receipt.chain)?.name}</td>
                <td className="number optional-column">{receipt.line_count}</td>
                <td className="number">{formatMoney(receipt.total_cents)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </section>
  )
}

/** Va plegada: que un ticket ya estuviera no es un problema. */
function DuplicateList({ duplicates }: { duplicates: ImportResult[] }) {
  return (
    <section className="panel">
      <h2>Ya los tenías</h2>
      <p>
        {duplicates.length === 1
          ? '1 fichero contiene un ticket repetido. No se ha contado otra vez.'
          : `${duplicates.length} ficheros contienen tickets repetidos. No se han contado otra vez.`}
      </p>
      <details>
        <summary>Ver cuáles</summary>
        <ul className="upload-problems">
          {duplicates.map(({ file_name, message, receipt }, index) => (
            <li key={index}>
              <p>
                <Link to={`/tickets/${receipt?.id}`}>{file_name}</Link>
              </p>
              <p className="muted">{message}</p>
            </li>
          ))}
        </ul>
      </details>
    </section>
  )
}

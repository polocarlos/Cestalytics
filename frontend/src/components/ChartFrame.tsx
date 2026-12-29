import { type ReactNode, useId, useState } from 'react'

interface ChartFrameProps {
  title: string
  note?: ReactNode
  /** Los mismos datos que el gráfico, para quien prefiera leerlos. */
  columns: string[]
  rows: string[][]
  children: ReactNode
}

/** Gráfico con título y vista de tabla. */
export function ChartFrame({ title, note, columns, rows, children }: ChartFrameProps) {
  const [showsTable, setShowsTable] = useState(false)
  const titleId = useId()

  return (
    <section aria-labelledby={titleId} className="panel chart-frame">
      <div className="section-heading">
        <h2 id={titleId}>{title}</h2>
        <button type="button" className="link-button" onClick={() => setShowsTable(!showsTable)}>
          {showsTable ? 'Ver gráfico' : 'Ver tabla'}
        </button>
      </div>
      {showsTable ? <DataTable labelledBy={titleId} columns={columns} rows={rows} /> : children}
      {note && <p className="muted">{note}</p>}
    </section>
  )
}

interface DataTableProps {
  labelledBy: string
  columns: string[]
  rows: string[][]
}

/** La primera columna es texto; las demás, cifras alineadas a la derecha. */
export function DataTable({ labelledBy, columns, rows }: DataTableProps) {
  return (
    <div className="table-scroll" tabIndex={0} role="region" aria-labelledby={labelledBy}>
      <table>
        <thead>
          <tr>
            {columns.map((column, index) => (
              <th key={column} scope="col" className={index > 0 ? 'number' : undefined}>
                {column}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, rowIndex) => (
            <tr key={rowIndex}>
              {row.map((cell, index) => (
                <td key={index} className={index > 0 ? 'number' : undefined}>
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  )
}

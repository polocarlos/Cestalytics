import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router'
import { afterEach, expect, test, vi } from 'vitest'
import type { ImportResult } from '../api/types'
import { UploadPage } from './UploadPage'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

function makeResult(changes: Partial<ImportResult>): ImportResult {
  return {
    file_name: 'ticket.pdf',
    status: 'imported',
    message: 'Ticket importado.',
    receipt_id: 1,
    unrecognized_lines: [],
    ...changes,
  }
}

async function uploadFiles(fileNames: string[]) {
  render(
    <QueryClientProvider client={new QueryClient()}>
      <MemoryRouter>
        <UploadPage />
      </MemoryRouter>
    </QueryClientProvider>,
  )
  const files = fileNames.map((name) => new File(['%PDF-'], name, { type: 'application/pdf' }))
  await userEvent.upload(screen.getByLabelText(/Elige los PDF/), files)
}

test('muestra primero los ficheros con problemas', async () => {
  const results = [
    makeResult({ file_name: 'bueno.pdf' }),
    makeResult({ file_name: 'escaneado.pdf', status: 'scanned', receipt_id: null }),
  ]
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(Response.json(results)))

  await uploadFiles(['bueno.pdf', 'escaneado.pdf'])

  expect(await screen.findByText('Se ha importado 1 ticket de 2.')).toBeTruthy()
  const items = screen.getAllByRole('listitem').map((item) => item.textContent)
  expect(items[0]).toContain('escaneado.pdf')
  expect(items[1]).toContain('bueno.pdf')
})

test('explica qué hacer si la aplicación no responde', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

  await uploadFiles(['ticket.pdf'])

  expect((await screen.findByRole('alert')).textContent).toContain('contenedor sigue en marcha')
})

test('envía muchos ficheros por partes', async () => {
  const fetchMock = vi.fn().mockImplementation((_path: string, options: RequestInit) => {
    const count = (options.body as FormData).getAll('files').length
    return Promise.resolve(Response.json(Array.from({ length: count }, () => makeResult({}))))
  })
  vi.stubGlobal('fetch', fetchMock)

  await uploadFiles(Array.from({ length: 30 }, (_, index) => `${index}.pdf`))

  expect(await screen.findByText('Se han importado 30 tickets de 30.')).toBeTruthy()
  expect(fetchMock).toHaveBeenCalledTimes(2)
})

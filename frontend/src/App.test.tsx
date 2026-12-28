import { cleanup, render, screen } from '@testing-library/react'
import { afterEach, expect, test, vi } from 'vitest'
import { App } from './App'

afterEach(() => {
  cleanup()
  vi.unstubAllGlobals()
})

test('avisa de que la aplicación está en marcha', async () => {
  vi.stubGlobal('fetch', vi.fn().mockResolvedValue(new Response('{}', { status: 200 })))

  render(<App />)

  expect(await screen.findByText(/está en marcha/)).toBeTruthy()
})

test('explica qué hacer si la API no responde', async () => {
  vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('Failed to fetch')))

  render(<App />)

  expect(await screen.findByText(/Reinicia el contenedor/)).toBeTruthy()
})

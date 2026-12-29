import { expect, type Page, test } from '@playwright/test'
import { expectAccessible, expectNoHorizontalScroll } from './checks'

const SCREENS = ['/', '/productos', '/cesta', '/precios', '/mapa', '/tickets', '/subir']

/** Anota las consultas sin fichero y las peticiones a otros servidores. */
function watchRequests(page: Page) {
  const problems: string[] = []
  page.on('response', (response) => {
    if (response.status() >= 400) problems.push(`${response.status()} ${response.url()}`)
  })
  page.on('request', (request) => {
    const isOwn = request.url().startsWith('http://localhost') || request.url().startsWith('data:')
    if (!isOwn) problems.push(`externa ${request.url()}`)
    if (request.method() !== 'GET') problems.push(`${request.method()} ${request.url()}`)
  })
  return problems
}

test.beforeEach(async ({ page }) => {
  await page.route('https://tile.openstreetmap.org/**', (route) => route.abort())
})

test('todas las pantallas funcionan sin servidor', async ({ page }) => {
  const problems = watchRequests(page)
  await page.setViewportSize({ width: 360, height: 740 })
  for (const screen of SCREENS) {
    await page.goto(`/#${screen}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await page.waitForLoadState('networkidle')
    await expect(page.getByRole('alert')).toHaveCount(0)
    await expectAccessible(page)
    await expectNoHorizontalScroll(page, screen)
  }
  // El fondo del mapa es lo único que viene de fuera.
  expect(problems.filter((problem) => !problem.includes('tile.openstreetmap.org'))).toEqual([])
})

test('los periodos, los productos y los tickets tienen sus datos', async ({ page }) => {
  const problems = watchRequests(page)
  await page.goto('/')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('llevas gastados')
  const period = page.getByLabel('Periodo')
  for (const name of ['Últimos 3 meses', 'Últimos 12 meses', 'Este año', 'Todo']) {
    await period.selectOption(name)
    await page.waitForLoadState('networkidle')
  }
  await expect(period.locator('option')).toHaveCount(4)
  for (const name of ['Consum', 'Mercadona', 'Todos']) {
    await page.getByLabel('Supermercado').selectOption(name)
    await page.waitForLoadState('networkidle')
  }

  await page.goto('/#/productos')
  await page.getByRole('link', { name: 'Ternera guisar' }).click()
  await expect(page.getByRole('heading', { name: 'Importe de cada bandeja' })).toBeVisible()

  await page.goto('/#/tickets')
  await page.getByRole('list', { name: 'Tickets' }).getByRole('link').nth(3).click()
  await page.getByRole('link', { name: 'Ver cuánto costaría en otra fecha' }).click()
  await expect(page.getByRole('slider')).toBeVisible()
  await page.getByRole('button', { name: /al azar/ }).click()
  await expect(page.getByRole('button', { name: 'Probar con otros productos' })).toBeVisible()
  await expect(page.getByRole('slider')).toBeVisible()
  expect(problems).toEqual([])
})

test('no se pueden subir ficheros ni cambiar datos', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Usar con mis tickets' }).click()
  await expect(page.getByText('Esta demo no admite ficheros.')).toBeVisible()

  for (const screen of [...SCREENS, '/productos/1', '/tickets/1']) {
    await page.goto(`/#${screen}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await page.waitForLoadState('networkidle')
    await expect(page.locator('input[type="file"]')).toHaveCount(0)
    await expect(page.getByRole('button', { name: /Borrar|Corregir|Unir/ })).toHaveCount(0)
  }
})

import path from 'node:path'
import { expect, type Page, test } from '@playwright/test'
import { expectAccessible, expectNoHorizontalScroll } from './checks'

const PDF_DIR = path.join(process.env.E2E_DIR ?? '', 'pdf')
const RECEIPTS = ['compra-1.pdf', 'compra-2.pdf', 'compra-3.pdf', 'compra-4.pdf']
const SCREENS = [
  '/',
  '/productos',
  '/cesta',
  '/precios',
  '/catalogo',
  '/mapa',
  '/tickets',
  '/subir',
]

async function uploadFiles(page: Page, fileNames: string[]) {
  await page.goto('/#/subir')
  await page
    .getByLabel(/Elige los PDF/)
    .setInputFiles(fileNames.map((name) => path.join(PDF_DIR, name)))
  await expect(page.getByText(/^Se han? importado/)).toBeVisible()
}

/**
 * El área de cada recuadro, y no su lado, debe ser proporcional al precio. Se mide
 * lo que dibuja el navegador, con las cifras de la tabla.
 */
async function expectAreasMatchPrices(page: Page) {
  await page.getByText('Ver los precios uno a uno').click()
  // Espera a que los recuadros terminen de cambiar de tamaño.
  await page.waitForTimeout(500)
  const centsPerArea = await page.evaluate(() => {
    const readCents = (cell?: Element) =>
      Number(/[\d.,]+/.exec(cell?.textContent ?? '')?.[0].replace(/[.,]/g, ''))
    const rows = [...document.querySelectorAll('.time-machine tbody tr')]
    return ['.line-tile-base', '.line-tile'].flatMap((selector, column) =>
      [...document.querySelectorAll(`.line-slot > ${selector}`)].map((tile, index) => {
        const { width, height } = tile.getBoundingClientRect()
        return readCents(rows[index]?.children[column + 1]) / (width * height)
      }),
    )
  })
  expect(centsPerArea.length).toBeGreaterThan(10)
  // Todos los productos, antes y después, comparten la misma escala.
  expect(Math.max(...centsPerArea) / Math.min(...centsPerArea)).toBeLessThan(1.01)
}

test.beforeEach(async ({ page, request }) => {
  // Sin fondo de mapa: equivale a no tener conexión.
  await page.route('https://tile.openstreetmap.org/**', (route) => route.abort())
  await request.delete('/api/data')
})

test('de subir un PDF a corregir una categoría', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('main').getByRole('link', { name: 'Subir tickets' }).click()
  await uploadFiles(page, [...RECEIPTS, 'escaneado.pdf'])
  await expect(page.getByText('Se han importado 4 tickets de 5.')).toBeVisible()
  await expect(page.getByRole('listitem').first()).toContainText('parece escaneado')

  // 4,00 + 2,00 + 2,15 en enero y 5,62 en febrero.
  await page.getByRole('link', { name: 'Ver el resumen' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('5,62 € en 1 compra')
  await expect(page.getByText('suman 13,77 € en 4 compras')).toBeVisible()
  await expect(page.getByRole('cell', { name: /^\+25\s%$/ })).toBeVisible()

  await page.getByRole('link', { name: 'Cesta', exact: true }).click()
  await page.getByRole('link', { name: 'sin clasificar', exact: true }).click()
  await page.getByRole('link', { name: 'Cosa rara' }).click()
  const categorySelect = page.getByLabel('Categoría')
  const names = await categorySelect.locator('option:not([value=""])').allTextContents()
  expect(names.length).toBeGreaterThan(20)
  expect(names).toEqual(names.toSorted((a, b) => a.localeCompare(b, 'es')))
  await categorySelect.selectOption('Limpieza y hogar')
  await expect(page.getByText('Volver a la categoría automática')).toBeVisible()

  await page.getByRole('link', { name: 'Cesta', exact: true }).click()
  const row = page.getByRole('row', { name: /Limpieza y hogar/ })
  await expect(row).toContainText('3,00 €')
})

test('unir y separar dos productos', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/productos?buscar=leche')
  await page.getByRole('link', { name: 'Leche' }).click()
  await page.getByText('Unir con otro producto').click()
  await page.getByLabel(/Producto que se une/).selectOption('Cosa rara')
  await page.getByRole('button', { name: 'Unir productos' }).click()
  await expect(page.getByText('4,80 € en 3 tickets')).toBeVisible()

  await page.getByRole('button', { name: 'Separar COSA RARA' }).click()
  await expect(page.getByText('1,80 € en 2 tickets')).toBeVisible()
})

test('los filtros de fecha cambian los totales', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/')
  await page.getByLabel('Periodo').selectOption('Entre dos fechas')
  await page.getByLabel('Desde').fill('2026-01-01')
  await page.getByLabel('Hasta').fill('2026-01-31')
  await expect(page.getByRole('heading', { level: 1 })).toContainText(
    'En enero de 2026 gastaste 8,15 € en 3 compras',
  )
})

test('borrar pide confirmación', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/tickets')
  await page.getByRole('link', { name: '27 feb 2026' }).click()
  await page.getByRole('button', { name: 'Borrar ticket' }).click()
  await page.getByRole('button', { name: 'Cancelar' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('5,62')

  await page.getByRole('button', { name: 'Borrar ticket' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Borrar ticket' }).click()
  await expect(page.getByText('3 tickets')).toBeVisible()

  await page.getByRole('link', { name: 'Tus datos y copia de seguridad' }).click()
  await page.getByRole('button', { name: 'Borrar todos los datos' }).click()
  await page.getByRole('dialog').getByRole('button', { name: 'Borrar todos los datos' }).click()
  await expect(page.getByText('Datos borrados.')).toBeVisible()
  await page.goto('/#/tickets')
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Sube tus tickets')
})

test('una copia de seguridad recupera todo', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/datos')
  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Guardar una copia' }).click()
  const backupPath = await (await downloadPromise).path()
  await page.request.delete('/api/data')
  await uploadFiles(page, ['consum.pdf'])

  await page.goto('/#/datos')
  const restore = async (file: string) => {
    await page.getByLabel('Fichero de la copia').setInputFiles(file)
    await page.getByRole('button', { name: 'Recuperar la copia' }).click()
    await page.getByRole('dialog').getByRole('button', { name: 'Recuperar la copia' }).click()
  }
  await restore(path.join(PDF_DIR, 'compra-1.pdf'))
  await expect(page.getByText('Este fichero no es una copia de Cestalytics.')).toBeVisible()
  await restore(backupPath)
  await expect(page.getByText('Copia recuperada.')).toBeVisible()
  await expectAccessible(page)

  await page.goto('/#/')
  await expect(page.getByText('suman 13,77 € en 4 compras')).toBeVisible()
})

test('elegir un ticket lo muestra junto a la lista', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/tickets')
  await page.getByRole('link', { name: '27 feb 2026' }).click()
  await expect(page.getByRole('row', { name: /^Total/ })).toContainText('5,62')
  await expect(page.getByRole('list', { name: 'Tickets' }).getByRole('listitem')).toHaveCount(4)
  await expectAccessible(page)
})

test('una compra se puede ver con los precios de otro mes', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/tickets')
  await page.getByRole('link', { name: '27 feb 2026' }).click()
  await page.getByRole('link', { name: 'Ver cuánto costaría en otra fecha' }).click()

  const result = page.getByText(/esta compra cuesta/)
  await expect(result).toContainText('En febrero de 2026, esta compra cuesta 5,62')
  await page.getByRole('slider').press('Home')
  await expect(page.getByText(/Con los precios de enero de 2026/)).toBeVisible()
  await page.getByText('Ver los precios uno a uno').click()
  await expect(page.getByRole('row', { name: /Pan de prueba/ })).toContainText('1,20')
  await expectAccessible(page)
})

test('el resumen y los productos se recorren por pasillos', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/')
  await page
    .getByRole('main')
    .getByRole('link', { name: /^Otros y sin clasificar/ })
    .click()
  await expect(page.getByRole('heading', { level: 2 })).toHaveText(['Otros y sin clasificar'])
  await expect(page.getByRole('link', { name: 'Cosa rara' })).toBeVisible()

  await page.getByRole('button', { name: 'Todos los pasillos' }).click()
  await expect(page.getByRole('link', { name: 'Leche' })).toBeVisible()

  // El mismo directorio es un desplegable en un móvil.
  await page.setViewportSize({ width: 360, height: 740 })
  const place = page.getByLabel('Pasillo o categoría')
  await place.selectOption({ label: 'Lácteos y charcutería (1)' })
  await expect(page.getByRole('heading', { level: 2 })).toHaveText(['Lácteos y charcutería'])
  await place.selectOption('Todos los pasillos')
  await page.getByLabel('Precio').selectOption('Ha subido')
  await expect(page.getByRole('status')).toContainText('1 producto')
  await expectAccessible(page)
})

test('el catálogo se descarga a petición y se confirman las dudas', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/productos')
  await page.getByRole('link', { name: 'Catálogo de Mercadona' }).click()
  await page.getByRole('button', { name: 'Descargar' }).click()
  await expect(page.getByText(/^Al día\./)).toBeVisible()
  await expect(page.getByText('Queda 1 producto con un nombre parecido')).toBeVisible()
  await expectAccessible(page)
  await page.setViewportSize({ width: 360, height: 740 })
  await expectNoHorizontalScroll(page, 'El catálogo con dudas')

  await page.getByRole('button', { name: /^Leche es Leche desnatada inventada/ }).click()
  await expect(page.getByText('No queda ninguno.')).toBeVisible()

  await page.goto('/#/productos?buscar=leche')
  await page.getByRole('link', { name: 'Leche', exact: true }).click()
  await expect(page.getByText('Leche desnatada inventada')).toBeVisible()
  await expect(page.getByRole('definition').filter({ hasText: /^\+5,6\s%$/ })).toBeVisible()
  await expectAccessible(page)
  await expectNoHorizontalScroll(page, 'La ficha con catálogo')

  // Una pareja equivocada se puede cambiar buscando otra.
  await page.getByText('No es este producto').click()
  await page.getByLabel('Buscar en el catálogo').fill('leche entera')
  await page.getByRole('button', { name: /^Leche es Leche entera inventada/ }).click()
  await expect(page.locator('.lead').getByText('Leche entera inventada')).toBeVisible()
})

test('dos supermercados se suman y se pueden ver por separado', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/')
  // Con un solo supermercado no hay nada que elegir.
  await expect(page.getByRole('heading', { name: 'Últimas compras' })).toBeVisible()
  await expect(page.getByLabel('Supermercado')).toHaveCount(0)

  await uploadFiles(page, ['consum.pdf'])
  await page.goto('/#/')
  await expect(page.getByText('suman 19,37 € en 5 compras')).toBeVisible()
  await expect(page.getByRole('row', { name: /^Consum 1 compra/ })).toContainText('5,60')
  await expectAccessible(page)

  await page.getByLabel('Supermercado').selectOption('Consum')
  await expect(page.getByText('suman 5,60 € en 1 compra')).toBeVisible()
  // La elección se mantiene al cambiar de pantalla.
  await page.getByRole('link', { name: 'Productos', exact: true }).click()
  await expect(page.getByRole('link', { name: 'Pizza imaginaria' })).toBeVisible()
  await expect(page.getByRole('link', { name: 'Leche', exact: true })).toHaveCount(0)
  await expect(page.getByRole('link', { name: /^Catálogo/ })).toHaveCount(0)

  await page.getByRole('link', { name: 'Mapa' }).click()
  await expect(page.getByText('no traen su dirección')).toBeVisible()
  await page.getByRole('button', { name: 'Situar a mano: V.Ejemplo' }).click()
  await page.getByRole('button', { name: 'Situar en el centro del mapa' }).click()
  await expect(page.locator('path.leaflet-interactive')).toHaveCount(1)
})

test('todas las pantallas son accesibles y caben en un móvil', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.setViewportSize({ width: 360, height: 740 })
  const receipts = await page.request.get('/api/receipts')
  const products = await page.request.get('/api/products')
  const [receipt] = (await receipts.json()) as { id: number }[]
  const [product] = (await products.json()) as { id: number }[]
  const details = [`/tickets/${receipt?.id}`, `/productos/${product?.id}`]

  for (const screen of [...SCREENS, ...details]) {
    await page.goto(`/#${screen}`)
    await expect(page.getByRole('heading', { level: 1 })).toBeVisible()
    await page.waitForLoadState('networkidle')
    await expectAccessible(page)
    await expectNoHorizontalScroll(page, screen)
  }
})

test('se puede llegar al contenido con el teclado', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('link', { name: 'Productos' }).focus()
  await page.keyboard.press('Enter')
  await expect(page.getByRole('main')).toBeFocused()
  // Sin esta espera, Tab podría pulsarse antes de que exista el enlace.
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Sube tus tickets')
  await expectAccessible(page)
  await page.getByRole('main').focus()
  await page.keyboard.press('Tab')
  await expect(page.getByRole('main').getByRole('link', { name: 'Subir tickets' })).toBeFocused()
})

test('sin conexión se puede situar una tienda a mano', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page.goto('/#/mapa')
  await expect(page.getByText('Falta 1 tienda por situar.')).toBeVisible()
  await expect(page.getByText('No se ha podido cargar el fondo del mapa')).toBeVisible()
  await expect(page.getByRole('row', { name: /INVENTADA/ })).toContainText('13,77')

  await page.getByRole('button', { name: 'Buscar tiendas' }).click()
  await expect(page.getByText('OpenStreetMap no responde')).toBeVisible()

  await page.getByRole('button', { name: /Situar a mano/ }).click()
  await page.getByRole('button', { name: 'Situar en el centro del mapa' }).click()
  await expect(page.getByText('Falta 1 tienda por situar.')).toBeHidden()
  await expect(page.locator('path.leaflet-interactive')).toHaveCount(1)

  await page.getByRole('button', { name: /Ver en el mapa/ }).click()
  await page.getByRole('button', { name: /Corregir posición/ }).click()
  await page.getByRole('region', { name: 'Mapa de tiendas' }).click({ position: { x: 60, y: 200 } })
  await expect(page.getByRole('button', { name: 'Situar en el centro del mapa' })).toBeHidden()
})

test('la demo no se mezcla con los datos propios', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('main').getByRole('button', { name: 'Probar con datos de ejemplo' }).click()
  await expect(page.getByText('Estás viendo tickets inventados.')).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Lo que más ha subido' })).toBeVisible()
  await expectAccessible(page)

  await page.getByRole('link', { name: 'Ver el índice de precios' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Tu compra habitual')
  await page.getByRole('button', { name: /al azar/ }).click()
  await expect(page.getByRole('combobox', { name: 'Compra' })).toHaveValue('')
  await expect(page.getByRole('slider')).toBeVisible()
  await expectAccessible(page)
  await page.getByRole('slider').press('Home')
  await expectAreasMatchPrices(page)

  // Con muchas compras aparecen tablas que no salen con cuatro tickets.
  await page.setViewportSize({ width: 360, height: 740 })
  for (const screen of SCREENS) {
    await page.goto(`/#${screen}`)
    await page.waitForLoadState('networkidle')
    await expectNoHorizontalScroll(page, screen)
  }

  await page.goto('/#/subir')
  const downloadPromise = page.waitForEvent('download')
  await page.getByRole('link', { name: 'Ejemplo 1' }).click()
  const examplePath = await (await downloadPromise).path()
  await page.getByLabel(/Elige los PDF/).setInputFiles(examplePath)
  await expect(page.getByText('Se ha importado 1 ticket de 1.')).toBeVisible()

  await page.getByRole('button', { name: 'Salir de la demo' }).click()
  await expect(page.getByRole('heading', { level: 1 })).toContainText('Sube tus tickets')
  const ownReceipts = await page.request.get('/api/receipts')
  expect(await ownReceipts.json()).toEqual([])
})

test('se puede abrir la demo aunque haya tickets propios', async ({ page }) => {
  await uploadFiles(page, RECEIPTS)
  await page
    .getByRole('contentinfo')
    .getByRole('button', { name: /datos de ejemplo/ })
    .click()
  await expect(page.getByText('Estás viendo tickets inventados.')).toBeVisible()

  await page.getByRole('button', { name: 'Salir de la demo' }).click()
  await expect(page.getByText('suman 13,77 € en 4 compras')).toBeVisible()
})

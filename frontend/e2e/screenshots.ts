import { expect, test } from '@playwright/test'

/**
 * Capturas del README, siempre con los datos inventados de la demo.
 * Uso: npm run build && npm run screenshots
 */

const OUTPUT_DIR = '../docs/capturas'

test('capturas del README', async ({ page }) => {
  await page.goto('/')
  await page.getByRole('main').getByRole('button', { name: 'Probar con datos de ejemplo' }).click()
  await expect(page.getByRole('heading', { name: 'Gasto por mes' })).toBeVisible()
  await page.screenshot({ path: `${OUTPUT_DIR}/resumen.png`, fullPage: true })

  await page.goto('/#/productos?buscar=ternera')
  await page.getByRole('link', { name: 'Ternera guisar' }).click()
  await expect(page.getByRole('heading', { name: 'Importe de cada bandeja' })).toBeVisible()
  await page.screenshot({ path: `${OUTPUT_DIR}/producto.png` })

  await page.goto('/#/cesta')
  await expect(page.getByRole('heading', { name: 'Evolución de la cesta' })).toBeVisible()
  await page.screenshot({ path: `${OUTPUT_DIR}/cesta.png` })

  await page.goto('/#/precios?azar=7')
  await expect(page.getByRole('slider')).toBeVisible()
  await page.getByRole('slider').press('Home')
  // Espera a que los recuadros terminen de cambiar de tamaño.
  await page.waitForTimeout(500)
  await page.screenshot({ path: `${OUTPUT_DIR}/precios.png`, fullPage: true })

  await page.goto('/#/mapa')
  await expect(page.locator('path.leaflet-interactive').first()).toBeVisible()
  // Espera a que se cargue y termine de aparecer todo el fondo.
  await expect(page.locator('.leaflet-tile-loaded').first()).toBeVisible()
  await expect(page.locator('.leaflet-tile:not(.leaflet-tile-loaded)')).toHaveCount(0)
  await page.waitForTimeout(500)
  await page.screenshot({ path: `${OUTPUT_DIR}/mapa.png` })
})

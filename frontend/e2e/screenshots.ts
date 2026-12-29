import { expect, type Page, test } from '@playwright/test'

/**
 * Capturas del README, siempre con los datos inventados de la demo. Cada una se
 * dibuja dentro de un monitor de 16:9.
 * Uso: npm run build && npm run screenshots
 */

const OUTPUT_DIR = '../docs/capturas'
const SCREEN = { width: 1440, height: 810 }

test('capturas del README', async ({ page, context }) => {
  test.setTimeout(90_000)
  await page.setViewportSize(SCREEN)
  const monitor = await context.newPage()

  // Antes de entrar en la demo, que no ofrece copias de seguridad.
  await page.goto('/#/datos')
  await expect(page.getByRole('heading', { name: 'Copia de seguridad' })).toBeVisible()
  await capture(page, monitor, 'tus-datos')

  await page.goto('/')
  await page.getByRole('main').getByRole('button', { name: 'Probar con datos de ejemplo' }).click()
  await expect(page.getByRole('heading', { name: 'Gasto por mes' })).toBeVisible()
  await expect(page.getByRole('heading', { name: 'Lo que más ha subido' })).toBeVisible()
  await capture(page, monitor, 'resumen')

  await page.goto('/#/productos')
  await expect(page.getByRole('heading', { name: 'Carne' })).toBeVisible()
  await capture(page, monitor, 'productos')

  await page.goto('/#/productos?buscar=ternera')
  await page.getByRole('link', { name: 'Ternera guisar' }).click()
  await expect(page.getByRole('heading', { name: 'Importe de cada bandeja' })).toBeVisible()
  await capture(page, monitor, 'producto')

  await page.goto('/#/cesta')
  await expect(page.getByRole('heading', { name: 'Evolución de la cesta' })).toBeVisible()
  await capture(page, monitor, 'cesta')

  await page.goto('/#/precios?azar=7')
  await expect(page.getByRole('slider')).toBeVisible()
  await capture(page, monitor, 'precios')
  await page.getByRole('slider').press('Home')
  await page.getByRole('heading', { name: 'La misma compra, en otra fecha' }).evaluate((title) => {
    window.scrollTo(0, title.getBoundingClientRect().top + window.scrollY - 150)
  })
  // Espera a que los recuadros terminen de cambiar de tamaño.
  await page.waitForTimeout(500)
  await capture(page, monitor, 'otra-fecha')

  await page.goto('/#/tickets')
  await page.getByRole('list', { name: 'Tickets' }).getByRole('link').nth(1).click()
  await expect(page.getByRole('row', { name: /^Total/ })).toBeVisible()
  await capture(page, monitor, 'tickets')

  await page.goto('/#/mapa')
  await expect(page.locator('path.leaflet-interactive').first()).toBeVisible()
  // Espera a que se cargue y termine de aparecer todo el fondo.
  await expect(page.locator('.leaflet-tile-loaded').first()).toBeVisible()
  await expect(page.locator('.leaflet-tile:not(.leaflet-tile-loaded)')).toHaveCount(0)
  await page.waitForTimeout(500)
  await capture(page, monitor, 'mapa')
})

/** Guarda la pantalla actual dentro del dibujo de un monitor, con fondo transparente. */
async function capture(page: Page, monitor: Page, name: string) {
  // Sin el ratón encima de un gráfico ni un control con el foco.
  await page.mouse.move(0, 0)
  await page.locator('*:focus').evaluateAll((elements) => {
    for (const element of elements as HTMLElement[]) element.blur()
  })
  const screenshot = await page.screenshot()
  await monitor.setViewportSize({ width: SCREEN.width + 80, height: SCREEN.height + 180 })
  await monitor.setContent(`
    <style>
      body { margin: 0; background: transparent; }
      #monitor { width: ${SCREEN.width + 40}px; padding: 10px 20px 0; }
      #screen { padding: 18px 18px 22px; border-radius: 18px; background: #1d2126; }
      img { display: block; width: 100%; aspect-ratio: 16 / 9; border-radius: 3px; }
      #neck { width: 190px; height: 62px; margin: 0 auto; background: #a9b1bb;
              clip-path: polygon(8% 0, 92% 0, 100% 100%, 0 100%); }
      #foot { width: 340px; height: 12px; margin: 0 auto; border-radius: 8px 8px 3px 3px;
              background: #c3cad2; }
    </style>
    <div id="monitor">
      <div id="screen">
        <img alt="" src="data:image/png;base64,${screenshot.toString('base64')}" />
      </div>
      <div id="neck"></div>
      <div id="foot"></div>
    </div>`)
  await monitor.locator('img').evaluate((image: HTMLImageElement) => image.decode())
  await monitor
    .locator('#monitor')
    .screenshot({ path: `${OUTPUT_DIR}/${name}.png`, omitBackground: true })
}

# Desarrollo

Necesitas [uv](https://docs.astral.sh/uv/) y Node.js 26. uv descarga la versión de Python si hace falta.

## Arrancar con recarga automática

En una terminal, la API:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

En otra, la web:

```bash
cd frontend
npm install
npm run dev
```

Abre <http://localhost:5173>. Vite reenvía a la API las peticiones que empiezan por `/api`. La documentación interactiva de la API está en <http://localhost:8000/api/docs>.

## Comprobaciones

Son las mismas que ejecuta la integración continua.

| Carpeta | Órdenes |
|---|---|
| `backend/` | `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest` |
| `frontend/` | `npm run lint`, `npm run format:check`, `npm run test`, `npm run build`, `npm run test:e2e`, `npm run build:demo`, `npm run test:demo` |

`npm run test:e2e` recorre la aplicación completa en un navegador, con PDF inventados y una base de datos temporal. Necesita la web compilada con `npm run build` y un navegador:

- Para descargar el de Playwright: `npx playwright install chromium`.
- Para usar uno que ya tengas, define la variable `PLAYWRIGHT_CHANNEL`, por ejemplo con el valor `msedge` o `chrome`.

## Organización

- `backend/app/api/`: rutas HTTP, sin lógica de negocio.
- `backend/app/parsers/`: un parser por supermercado. Reciben texto y devuelven datos.
- `backend/app/services/`: lectura de PDF, importación, productos, IVA y estadística de bandejas.
- `backend/app/categorization/`: categorías y palabras que las identifican, en `catalog.toml`.
- `backend/app/db/`: tablas y migraciones.
- `backend/app/demo/`: tickets inventados de la demo.
- `backend/app/desktop/`: programa de Windows, con su ventana y su servidor.
- `backend/tests/`: tests con tickets inventados.
- `frontend/src/pages/`: una pantalla por fichero.
- `frontend/src/components/`: piezas que comparten las pantallas.
- `frontend/src/aisles.ts`: pasillos que reúnen las categorías y su color.
- `frontend/src/productFilters.ts`: filtros y agrupación de la lista de productos.
- `frontend/src/publicDemo.ts`: diferencias de la demo pública.
- `frontend/src/productIcon.ts`: palabras que deciden el dibujo de cada producto.
- `frontend/src/api/`: llamadas a la API y forma de sus respuestas.
- `frontend/e2e/`: pruebas en el navegador.
- `frontend/src/styles/`: colores, tipografía y estilos generales.

## Cambiar la base de datos

En desarrollo está en `backend/data/cestalytics.db`. Al arrancar, la API aplica las migraciones pendientes. Si cambias `app/db/models.py`, crea una migración y revísala antes de usarla:

```bash
cd backend
uv run alembic upgrade head
uv run alembic revision --autogenerate --rev-id 0003 -m "qué cambia"
```

Un test comprueba que las migraciones y los modelos coinciden.

## Actualizar el IPC

Los datos del INE van en `backend/app/services/cpi.json`. Para añadir los últimos meses publicados:

```bash
cd backend
uv run python -m scripts.update_cpi
```

## Tickets reales en los tests

Si existe `tickets/mercadona/`, `uv run pytest` importa también esos PDF en una base de datos temporal. La prueba solo compara recuentos y nunca muestra contenido. Sin esa carpeta, se omite.

## Demo, PDF de ejemplo y capturas

La demo se genera al pulsar «Probar con datos de ejemplo», a partir de los productos de `backend/app/demo/products.py`. Si cambias el generador, actualiza también:

- Los PDF descargables: `uv run python -m scripts.make_example_pdfs`, desde `backend/`.
- Las capturas del README: `npm run build` y `npm run screenshots`, desde `frontend/`.

## Demo pública

`npm run build:demo` crea en `frontend/dist-demo/` una versión sin servidor, con compras inventadas. Para verla: `npx vite preview --mode demo`. Su funcionamiento está explicado en [el contrato](../contrato/10-demo-publica.md).

Si añades una consulta a la API que use la web, añádela también a `backend/scripts/export_demo.py`. Si añades una acción que guarde cambios, envuélvela en `LocalOnly`.

Para publicarla en GitHub Pages, ejecuta a mano el flujo «Publicar la demo» en la pestaña Actions.

## Publicar una versión

```bash
git tag v1.0.0
git push origin v1.0.0
```

El flujo «Publicar una versión» prepara el programa de Windows, la imagen y la página de descarga, con el texto de `docs/notas-version.md`. Espera a que la CI de `main` termine bien antes de subir la etiqueta.

Los accesos de Windows para Docker están en `instalacion/docker/`: escríbelos sin acentos.

### Programa de Windows

Para crearlo y probarlo en tu equipo, con Windows:

```bash
cd frontend && npm run build && cd ../backend
uv run --group desktop python -m scripts.build_desktop
uv run python -m scripts.check_desktop dist/Cestalytics/Cestalytics.exe
```

La prueba usa una carpeta de datos temporal, no la tuya. Si tienes Cestalytics abierta, define antes `CESTALYTICS_PORT` con otro puerto, por ejemplo 8521. Hay que crearlo con el Python que descarga uv: con otros puede faltar una biblioteca.

## Datos personales

`tickets/`, las bases de datos, `.env` y `config/secrets/` están excluidos de Git. No uses tickets reales en tests ni en capturas: para eso está la demo.

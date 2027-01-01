# Arquitectura

## Vista general

```
Navegador ── http://localhost:8080
                  │
        ┌─────────▼──────────┐
        │ Contenedor app     │
        │  API (FastAPI)     │──► Nominatim (solo al situar tiendas)
        │  Web compilada     │──► Hugging Face (solo al pedir el catálogo)
        └─────────┬──────────┘
          Volumen Docker: SQLite

Navegador ──► teselas de OpenStreetMap (solo al abrir el mapa)
```

## Un solo contenedor (D3)

`docker compose up` levanta un único contenedor con todo lo necesario. Quien lo use no instala Python ni Node. En Windows hay además un programa que no necesita Docker, con el mismo código: ver [12-instalacion.md](12-instalacion.md).

La imagen se construye en dos etapas. En la primera, Node compila la web. La segunda contiene Python, la API y la web ya compilada. Node no hace falta para ejecutar la app, así que no ocupa espacio en la imagen final.

El código sigue separado en `frontend/` y `backend/`. Para desarrollar con recarga automática se arrancan ambos en local, con Python y Node instalados.

## Tecnologías

| Pieza | Elección | Motivo |
|---|---|---|
| API | Python y FastAPI | Encaja con la lectura de PDF y genera documentación de la API |
| Datos | SQLite, SQLAlchemy y Alembic | Un fichero y migraciones versionadas |
| PDF | `pdfplumber` (MIT) | Mismo texto que PyMuPDF, cuya licencia AGPL impondría condiciones que no encajan con un proyecto MIT |
| Web | React, TypeScript y Vite | Conocido y fácil de evaluar en un portfolio |
| Datos en la web | TanStack Query y React Router | Evitan escribir a mano la caché y la navegación |
| Gráficos | Recharts | Suficiente para líneas y barras |
| Mapa | Leaflet, sin `react-leaflet` | La licencia Hippocratic de `react-leaflet` añade condiciones propias |
| Programa de Windows | PyInstaller y pywebview | Un ejecutable con ventana propia que usa el motor de Edge ya instalado, sin incluir otro navegador |
| Calidad | pytest, Ruff, mypy, Vitest y Playwright | Tests por capa y un recorrido completo |

Las versiones se fijan en la fase 0. El `.venv` actual usa Python 3.15; se comprobará que todas las dependencias lo soportan en la imagen Linux.

## Estructura

```
backend/
  app/
    api/          rutas HTTP, sin lógica de negocio
    parsers/      uno por supermercado y la lista de los admitidos
    services/     importación, IVA, categorías, geocodificación, análisis
    db/           modelos y migraciones
    demo/         generador de tickets inventados
    desktop/      programa de Windows: ventana y servidor
    ai/           solo la interfaz, en su fase
  tests/
frontend/src/     pantallas, componentes, cliente de la API
contrato/  docs/
```

## API

| Método y ruta | Función |
|---|---|
| `POST /api/imports` | Sube uno o varios PDF y devuelve el resultado de cada uno |
| `GET /api/receipts`, `GET` y `DELETE /api/receipts/{id}` | Lista con el gasto por categoría, detalle y borrado |
| `POST /api/receipts/{id}/accept` | Acepta un ticket por revisar |
| `GET /api/products`, `PATCH /api/products/{id}` | Lista con los precios pagados y corrección |
| `POST /api/products/{id}/merge`, `/unmerge` | Une o separa nombres |
| `GET /api/products/{id}/prices` | Evolución del precio |
| `GET /api/analytics/{summary,basket,essentials,vat,price-changes}` | Análisis, con filtro de fecha y de supermercado |
| `GET /api/prices/index` | Índice de precios personal e IPC |
| `GET /api/prices/receipts/{id}`, `GET /api/prices/sample?seed=` | Un ticket, o productos al azar, con los precios de cada mes |
| `GET /api/catalog`, `POST /api/catalog/update` | Estado y descarga del catálogo de Mercadona |
| `GET /api/catalog/pending`, `GET /api/catalog/search?q=` | Productos por confirmar y búsqueda |
| `GET`, `PUT` y `DELETE /api/products/{id}/catalog` | Pareja de un producto, elección y vuelta a la automática |
| `GET /api/supermarkets` | Supermercados admitidos y cuántos tickets hay de cada uno |
| `GET /api/categories`, `PATCH /api/categories/{id}` | Categorías y cuáles son básicas |
| `GET /api/stores`, `PATCH /api/stores/{id}` | Tiendas y corrección de posición |
| `POST /api/stores/{id}/geocode` | Busca coordenadas |
| `GET` y `POST /api/backup` | Guarda o recupera una copia de seguridad |
| `GET /api/export.csv`, `DELETE /api/data` | Exportación y borrado total |

La demo responde a las mismas rutas en `/demo-api`, sobre otra base de datos. Añade `POST /demo-api/reload`, que la crea desde cero.

La importación es síncrona: extraer el texto de 209 tickets llevó menos de 2 segundos con 6 procesos. No hace falta una cola de tareas.

## Mapa y geocodificación

1. Se geocodifica solo cuando el usuario lo pide, con aviso de que la dirección de la tienda y el nombre del supermercado se envían a Nominatim.
2. El resultado se guarda en la tienda y no se repite.
3. Se respeta el máximo de una petición por segundo, con identificación genérica de la app y sin datos del usuario.
4. Se hacen varios intentos, de más a menos preciso: la dirección completa, el nombre de la calle con el número y el código postal, el único supermercado de la cadena en ese código postal y, por último, el centro del código postal. Todo resultado debe estar en la misma zona, y se marca como aproximado si no es la dirección exacta.
5. Si no hay resultado, el usuario coloca el marcador.
6. Se muestra la atribución a OpenStreetMap.
7. El repositorio **no incluye** un catálogo con las tiendas reales del autor.

## Privacidad y seguridad

- El puerto se publica solo en `127.0.0.1`, porque la app no tiene contraseña.
- Las peticiones que modifican datos comprueban el origen, para que otra web abierta no pueda usarlas.
- El PDF se procesa en memoria y se descarta (D4). Se guardan su nombre y su huella digital para reconocerlo si se vuelve a subir. Se conserva un texto saneado para poder reprocesar cuando mejore un parser.
- El saneado usa **lista de permitidos**: solo pasan tienda, fecha, factura, productos, totales e IVA. Lo desconocido se descarta.
- Límites: 5 MB por fichero, comprobación de que es un PDF y tiempo máximo de lectura.
- Los registros no incluyen contenido de los tickets.
- Fuentes e iconos van incluidos en la app. Sin analítica ni telemetría.
- Con Docker, SQLite usa un volumen y no una carpeta de Windows, para evitar problemas de bloqueo. El programa de Windows no tiene ese problema: abre el fichero directamente.

## Capa de IA (prevista, no implementada)

La app funciona completa sin ella. El módulo `ai/` dependerá del resto, nunca al revés.

```python
class AIProvider(Protocol):
    def categorize(self, names: list[str], categories: list[str]) -> list[CategorySuggestion]: ...
    def group_names(self, names: list[str]) -> list[NameGroup]: ...
    def plan_query(self, question: str, schema: QuerySchema) -> AnalyticsQuery: ...
```

| Función | Qué aporta | Qué se envía |
|---|---|---|
| Categorizar | Resuelve lo que las reglas no reconocen | Nombres de producto |
| Unificar nombres | Propone abreviaturas y equivalencias entre cadenas | Nombres de producto y cadena |
| Decidir parejas del catálogo | Resuelve las dudosas y busca las que las reglas no encuentran | Nombres de producto, último precio y candidatos |
| Preguntar en lenguaje natural | «¿Cuánto gasté en fruta en verano?» | La pregunta y los nombres de los filtros disponibles |

Reglas para esa fase:

- Las sugerencias se guardan con origen `ai` y nunca pisan una corrección manual.
- La IA no escribe SQL. Elige una consulta de una lista cerrada, que se valida y se ejecuta en local.
- Antes de activarla, una pantalla enseña el contenido exacto que se enviará. Nunca incluye direcciones, tiendas, datos de pago ni números de factura.
- Los nombres de producto pueden revelar salud o hábitos. El aviso lo dirá, y se podrán excluir categorías.
- La clave se guarda en un fichero propio del volumen, fuera de la base de datos y de las exportaciones. La API solo devuelve los 4 últimos caracteres.

## Estilo de código

Prima que se entienda al leerlo, aunque ocupe más líneas:

- Funciones cortas, con una sola tarea y nombres completos en inglés.
- Tipos en todas las funciones públicas.
- Pasos intermedios con nombre en lugar de expresiones encadenadas.
- Expresiones regulares comentadas, con un ejemplo de la línea que reconocen.
- Comentarios para explicar el porqué, no lo que ya dice el código.

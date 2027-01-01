# Cestalytics

Aplicación local que lee tus tickets digitales de supermercado en PDF y te enseña en qué se va el dinero y cómo cambian los precios. Tus datos se quedan en tu ordenador.

Admite tickets de **Mercadona** y **Consum**, y está preparada para [añadir otros](docs/nuevo-supermercado.md).

**[Pruébala en Internet](https://polocarlos.github.io/Cestalytics/)**, con compras inventadas y sin instalar nada.

![Resumen: gasto por mes y productos que más suben y bajan de precio](docs/capturas/resumen.png)

## Instálala

**En Windows**, descarga `Cestalytics-Windows.zip` de [la última versión](https://github.com/polocarlos/Cestalytics/releases/latest), descomprímelo y haz doble clic en **Cestalytics**. Se abre en su propia ventana. No hay que instalar nada más.

**En Mac y Linux**, instala [Docker Desktop](https://www.docker.com/products/docker-desktop/), descarga `Cestalytics-Docker.zip`, descomprímelo, escribe `docker compose up --detach --no-build --wait` en esa carpeta y abre <http://localhost:8080>.

Después, pulsa **Subir tickets** y elige los PDF de tu ticket digital. Puedes subirlos todos a la vez.

La [guía de instalación](docs/instalacion.md) explica cómo actualizarla, guardar una copia de seguridad, desinstalarla y resolver los problemas más frecuentes.

Si has clonado el repositorio y quieres usar su código, ejecuta `docker compose up --build`.

## Qué hace

- **Resumen:** gasto por mes y por supermercado, y productos que más suben y bajan de precio.
- **Productos:** evolución del precio de cada uno.
- **Cesta:** gasto por categoría, porcentaje de primera necesidad e IVA pagado.
- **Precios:** cuánto ha subido tu compra habitual frente al IPC de alimentos, y cuánto costaría cualquier ticket en otra fecha.
- **Catálogo de Mercadona**, opcional: nombre completo, formato y precio actual de los productos que compras allí.
- **Mapa:** compras por tienda, sobre OpenStreetMap.
- **Tickets:** detalle de cada compra. Los repetidos no cuentan dos veces.

También puedes corregir categorías, unir nombres del mismo producto, guardar una copia de seguridad, exportarlo todo a CSV o borrarlo.

## Pantallas

Todas las capturas son de la demo, con compras inventadas.

| | |
|---|---|
| ![Productos agrupados por pasillos, con su evolución](docs/capturas/productos.png) | ![Ficha de una bandeja de carne, con el importe de cada compra](docs/capturas/producto.png) |
| **Productos.** Por pasillos, con su evolución y su último precio | **Ficha.** Historial de un producto y su importe habitual |
| ![Índice de precios personal comparado con el IPC](docs/capturas/precios.png) | ![Una compra dividida en recuadros que crecen o encogen con el precio](docs/capturas/otra-fecha.png) |
| **Precios.** Tu compra habitual frente al IPC de alimentos | **La misma compra, en otra fecha.** El área de cada recuadro es su precio |
| ![Gasto por categoría, primera necesidad e IVA](docs/capturas/cesta.png) | ![Lista de tickets y detalle del elegido](docs/capturas/tickets.png) |
| **Cesta.** En qué se va el dinero, primera necesidad e IVA | **Tickets.** Cada compra, con el IVA de sus productos |

![Mapa con un círculo por tienda y la lista de compras](docs/capturas/mapa.png)

**Mapa.** Compras por tienda, sobre OpenStreetMap.

## Detalles interesantes

**IVA de cada producto.** El ticket no lo indica: solo dice cuánto suma cada tipo. Cestalytics busca los repartos de productos que cuadran al céntimo. Si un producto tiene el mismo tipo en todos, queda demostrado. El resto se deduce de tickets cercanos o se deja sin determinar. El código está en [vat.py](backend/app/services/vat.py).

**Bandejas de peso variable.** Una bandeja de carne cuesta distinto en cada compra porque pesa distinto, y el ticket no dice cuánto. Se estima su importe habitual con la t de Student, y solo se avisa de una subida si es estadísticamente clara. El código está en [tray_prices.py](backend/app/services/tray_prices.py).

**Índice de precios personal.** Compara cada producto consigo mismo, mes a mes, y los combina con una media geométrica ponderada por gasto. Así, una oferta pasajera o comprar cosas más caras no parecen inflación. El código está en [price_index.py](backend/app/services/price_index.py).

**Del nombre abreviado al producto real.** El ticket dice «Q. UNTAR SUAVE» y no lleva código de barras. Se busca en los 4.400 productos del catálogo por palabras, precio, sección y formato. Las parejas dudosas las confirmas tú. El código está en [catalog_matching.py](backend/app/services/catalog_matching.py).

**Nada se da por bueno sin comprobar.** Si los productos o el IVA de un ticket no suman el total, queda pendiente de revisión y no cuenta en los análisis.

## Privacidad

- Los PDF no se guardan. Los datos de la tarjeta y el número de socio se descartan al leerlos.
- La aplicación solo es accesible desde tu ordenador.
- Solo usa Internet en dos casos:
  - **Mapa.** Descarga el fondo de OpenStreetMap y, si pulsas «Buscar tiendas», envía la dirección de las tiendas y el nombre del supermercado a su buscador, Nominatim.
  - **Catálogo de Mercadona**, si pulsas «Descargar». Se baja entero, así que nadie sabe qué compras.

## Limitaciones

- Solo lee tickets digitales de Mercadona y Consum, no escaneados ni fotografiados.
- No compara precios entre supermercados: cada uno abrevia los nombres a su manera.
- El ticket no indica el tamaño de los envases, así que un cambio de formato puede parecer un cambio de precio.
- El gasto mostrado es el de los tickets que subas.

## Tecnología

Python, FastAPI, SQLAlchemy y SQLite en la API; React, TypeScript, Recharts y Leaflet en la web. Todo se ejecuta en un único contenedor o, en Windows, en un programa con su propia ventana, hecho con pywebview.

- [Guía de desarrollo](docs/desarrollo.md)
- [Cómo añadir un supermercado](docs/nuevo-supermercado.md)
- [Contrato del proyecto](contrato/README.md): alcance, decisiones y plan

## Licencia

[MIT](LICENSE). Proyecto independiente, sin relación con Mercadona ni con Consum. IPC: Instituto Nacional de Estadística (INE). Catálogo: copia de [datania](https://github.com/datania/mercadona-catalog), que no se incluye en este repositorio. Mapas © colaboradores de [OpenStreetMap](https://www.openstreetmap.org/copyright).

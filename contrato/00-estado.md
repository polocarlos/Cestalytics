# Estado del proyecto

**A 29 de diciembre de 2026.** Este documento resume hasta dónde se ha llegado y por dónde seguir. El detalle de cada tema está en su propio documento.

## En una frase

La aplicación está completa para uso personal: lee los tickets de Mercadona, analiza el gasto y los precios, y los compara con el IPC y con el catálogo actual. Queda publicarla y añadirle funciones con IA.

## Fases

| Fase | Contenido | Estado |
|---|---|---|
| 0 a 5 | Primera versión: lectura de tickets, categorías, IVA, análisis, mapa y demo | Terminada |
| 6 | Rediseño de la interfaz | Terminada |
| 7 | Índice de precios personal y compras en otra fecha | Terminada |
| 8 | Catálogo de Mercadona | Programada. Falta el visto bueno del autor |
| 9 | Demo pública en Internet, con datos inventados | Sin empezar |
| 10 | Funciones con IA | Sin empezar. Necesita su propio contrato |

## Qué hace hoy

- **Tickets:** importa los PDF, detecta los repetidos y aparta los que no cuadran.
- **Resumen y cesta:** gasto por mes y por categoría, primera necesidad e IVA.
- **Productos:** 24 categorías en 12 pasillos, evolución del precio y filtros.
- **Precios:** índice personal frente al IPC de alimentos, y cualquier compra con los precios de otro mes.
- **Catálogo:** nombre completo, formato y precio actual, si el usuario lo descarga.
- **Mapa:** compras por tienda.
- **Control:** corregir categorías, unir nombres, elegir parejas del catálogo, exportar a CSV y borrarlo todo.

## Resultados con los 196 tickets reales

| Medida | Resultado |
|---|---|
| Tickets que se importan y cuadran al céntimo | 196 de 196 |
| Gasto con categoría automática | 98 % |
| Líneas con IVA determinado, con el catálogo | 1.708 de 1.863 (92 %) |
| Productos que entran en el índice de precios | 61 de 573, el 36,4 % del gasto |
| Productos con pareja automática en el catálogo | 331 de 573, el 60 % del gasto |

## Calidad

- 192 tests del backend, 31 de la web y 13 recorridos en un navegador. Estos últimos comprueban también el contraste, el teclado y el ancho de un móvil.
- La integración continua repite las comprobaciones en cada subida, construye la imagen de Docker y vigila que no se cuelen tickets ni claves.

## Límites conocidos

- Solo lee tickets digitales de Mercadona. No lee tickets escaneados ni de otras cadenas.
- El ticket no indica el peso de las bandejas, así que su cambio de precio es una estimación.
- Dos formatos con el mismo nombre se separan por sus precios. Si la diferencia es pequeña, pueden mezclarse.
- En las compras vistas en otra fecha, algo más de la mitad del importe es estimado.
- El IPC se actualiza a mano, con un script.
- El catálogo lo publica un tercero a partir de una API no oficial: puede dejar de estar disponible. La aplicación funciona sin él.

## Pendiente

1. Visto bueno de la fase 8.
2. Hacer más visible el acceso al catálogo, que hoy es un enlace en Productos.
3. Fase 9: decidir dónde se aloja la demo y cómo se impide subir tickets reales.
4. Fase 10: escribir su contrato. La primera función prevista es decidir las parejas dudosas del catálogo.
5. Hacer público el repositorio, cuando lo decida el autor.

# Estado del proyecto

**A 31 de diciembre de 2026.** Este documento resume hasta dónde se ha llegado y por dónde seguir. El detalle de cada tema está en su propio documento.

## En una frase

La aplicación está completa para uso personal: lee los tickets de Mercadona y Consum, analiza el gasto y los precios, y los compara con el IPC y con el catálogo actual. La demo está publicada en Internet y la aplicación se puede descargar. En Windows se abre en su propia ventana desde la versión 1.1.0. Queda añadir funciones con IA.

## Fases

| Fase | Contenido | Estado |
|---|---|---|
| 0 a 5 | Primera versión: lectura de tickets, categorías, IVA, análisis, mapa y demo | Terminada |
| 6 | Rediseño de la interfaz | Terminada |
| 7 | Índice de precios personal y compras en otra fecha | Terminada |
| 8 | Catálogo de Mercadona | Terminada |
| 9 | Demo pública en Internet, con datos inventados | Terminada: <https://polocarlos.github.io/Cestalytics/> |
| 10 | Varios supermercados: Consum | Terminada |
| 11 | Instalación más sencilla y copia de seguridad | [Publicada](https://github.com/polocarlos/Cestalytics/releases). La versión 1.1.0 añade la ventana propia en Windows. Falta el visto bueno del autor |
| 12 | Funciones con IA | Sin empezar. Necesita su propio contrato |

## Qué hace hoy

- **Tickets:** importa los PDF, detecta los repetidos y aparta los que no cuadran.
- **Resumen y cesta:** gasto por mes y por categoría, primera necesidad e IVA.
- **Productos:** 24 categorías en 12 pasillos, evolución del precio y filtros.
- **Precios:** índice personal frente al IPC de alimentos, y cualquier compra con los precios de otro mes.
- **Catálogo:** nombre completo, formato y precio actual, si el usuario lo descarga.
- **Mapa:** compras por tienda.
- **Control:** corregir categorías, unir nombres, elegir parejas del catálogo, guardar y recuperar copias, exportar a CSV y borrarlo todo.

## Resultados con los 196 tickets reales de Mercadona

| Medida | Resultado |
|---|---|
| Tickets que se importan y cuadran al céntimo | 196 de 196 |
| Gasto con categoría automática | 98 % |
| Líneas con IVA determinado, con el catálogo | 1.708 de 1.863 (92 %) |
| Productos que entran en el índice de precios | 61 de 573, el 36,4 % del gasto |
| Productos con pareja automática en el catálogo | 331 de 573, el 60 % del gasto |

## Calidad

- 238 tests del backend, 37 de la web y 18 recorridos en un navegador, 3 de ellos de la demo pública. Estos últimos comprueban también el contraste, el teclado y el ancho de un móvil.
- La integración continua repite las comprobaciones en cada subida, construye la imagen de Docker, crea y prueba el programa de Windows, y vigila que no se cuelen tickets ni claves.

## Límites conocidos

- Solo lee tickets digitales de Mercadona y Consum. No lee tickets escaneados ni de otras cadenas.
- El lector de Consum se ha probado con 13 tickets: puede faltar alguna variante.
- El ticket no indica el peso de las bandejas, así que su cambio de precio es una estimación.
- Dos formatos con el mismo nombre se separan por sus precios. Si la diferencia es pequeña, pueden mezclarse.
- En las compras vistas en otra fecha, algo más de la mitad del importe es estimado.
- El IPC se actualiza a mano, con un script.
- La ventana propia necesita WebView2, que Windows 11 ya trae. Si falta, se usa el navegador.
- El programa de Windows no está firmado, y Windows avisa al abrirlo por primera vez.
- El catálogo lo publica un tercero a partir de una API no oficial: puede dejar de estar disponible. La aplicación funciona sin él.

## Pendiente

1. Probar la guía de instalación con la descarga publicada, mejor en otro ordenador, y cerrar la fase 11.
2. Volver a ejecutar «Publicar la demo»: su página de instalación todavía no menciona el programa de Windows.
3. Fase 12: escribir su contrato. La primera función prevista es decidir las parejas dudosas del catálogo.

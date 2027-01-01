# Contrato de Cestalytics

**Estado: aprobado el 28 de diciembre de 2026.** Fases 0 a 10 terminadas. La fase 11, la instalación, tiene publicada la versión 1.0.0 y espera el visto bueno del autor.

Cestalytics es una aplicación local que lee los tickets digitales de supermercado en PDF y muestra en qué se va el dinero y cómo cambian los precios.

| Documento | Qué fija |
|---|---|
| [00-estado.md](00-estado.md) | **Resumen de hasta dónde se ha llegado y qué queda** |
| [01-hallazgos.md](01-hallazgos.md) | Qué contienen de verdad los PDF |
| [02-alcance.md](02-alcance.md) | Funciones de la v1, funciones posteriores y exclusiones |
| [03-arquitectura.md](03-arquitectura.md) | Componentes, API, privacidad y capa de IA prevista |
| [04-modelo-datos.md](04-modelo-datos.md) | Tablas, reglas de integridad y procedencia de cada dato |
| [05-parsers.md](05-parsers.md) | Lectura de tickets, validación, IVA y categorías |
| [06-diseno.md](06-diseno.md) | Identidad visual, pantallas y gráficos |
| [07-plan.md](07-plan.md) | Fases y criterios de aceptación |
| [08-precios.md](08-precios.md) | Índice de precios, IPC y compras en otra fecha |
| [09-catalogo.md](09-catalogo.md) | Catálogo de Mercadona: descarga, parejas y usos |
| [10-demo-publica.md](10-demo-publica.md) | Demo en Internet, sin servidor y con datos inventados |
| [11-supermercados.md](11-supermercados.md) | Mercadona, Consum y qué hace falta para añadir otro |
| [12-instalacion.md](12-instalacion.md) | Instalación, versiones y copia de seguridad |

## Decisiones tomadas

| Nº | Decisión | Resultado |
|---|---|---|
| D1 | Nombre | Cestalytics |
| D2 | Primera necesidad | Lista de categorías básicas, visible y editable. No se usa el IVA |
| D3 | Contenedores | Uno solo, con todo lo necesario. En Windows, además, un programa sin Docker, con ventana propia |
| D4 | PDF subidos | No se guardan. Queda un registro con su nombre para no contarlos dos veces |
| D5 | Licencia | MIT |
| D6 | Descarga desde Gmail | Fuera de la v1. Posible extra futuro |
| D7 | Idioma | Interfaz y documentación en español; código en inglés |
| D8 | Supermercados | Mercadona en la v1 y Consum desde la fase 10. Los productos de cada cadena van separados |
| D9 | Bandejas de peso variable | Estimación estadística del importe habitual |
| D10 | IVA por producto | Método sencillo y rápido. Lo que no se resuelve queda sin determinar |
| D11 | Estilo de código | Prima la legibilidad, aunque ocupe más líneas |
| D12 | Tickets escaneados | Aviso claro en la v1. El OCR se estudiará más adelante |
| D13 | Publicación del repositorio | Público desde el 29 de diciembre de 2026 |
| D14 | Productos del índice de precios | Solo los comprados más de 5 veces |
| D15 | Datos del catálogo de Mercadona | Copia semanal de datania, descargada entera y solo al pulsar un botón. Ni los datos ni las fotos se incluyen en el repositorio |

## Cambios al contrato

Una vez aprobado, todo cambio de alcance se anota aquí con fecha y motivo.

| Fecha | Cambio | Motivo |
|---|---|---|
| 31 de diciembre de 2026 | El programa de Windows muestra la web en su propia ventana. El navegador queda como reserva | Había que tener abiertas una ventana pequeña y el navegador, y cerrar solo este no la detenía |
| 29 de diciembre de 2026 | La fase 11 incluye un programa de Windows que no necesita Docker | Instalar Docker era el paso más difícil |
| 29 de diciembre de 2026 | Nueva fase 10: varios supermercados, empezando por Consum. La instalación pasa a ser la fase 11 y la IA, la 12 | La aplicación se había centrado demasiado en Mercadona |
| 29 de diciembre de 2026 | La demo pública no tiene servidor: lee respuestas calculadas de antemano | Garantiza que no puede recibir tickets reales, y se aloja gratis |
| 29 de diciembre de 2026 | Pasillos y categorías se filtran en un solo directorio de dos niveles, y se añade el filtro por cambio de precio | Había dos controles para lo mismo |
| 29 de diciembre de 2026 | Diseño más sobrio: dibujos pequeños, tablas en lugar de estanterías y un solo color en los gráficos | El aspecto recordaba a un juguete y no a una herramienta de análisis |
| 29 de diciembre de 2026 | Los formatos distintos con el mismo nombre se analizan por separado | Comprar una lata en lugar de un paquete parecía una bajada del 89 % |
| 29 de diciembre de 2026 | La fase 7 incluye ver una compra con los precios de otra fecha | Petición del autor: hace visible cuánto cambian los precios |
| 29 de diciembre de 2026 | El alcohol tiene categoría propia, «Cerveza, vino y licores» | El IPC de alimentos no lo incluye |
| 29 de diciembre de 2026 | Cabecera sobria, pasillos con colores apagados y dulces, frutos secos y preparados en pasillos distintos | El primer rediseño parecía poco serio y un pasillo mezclaba demasiado |
| 29 de diciembre de 2026 | Nueva fase 6 de rediseño, antes del índice de precios. Las demás se retrasan un puesto | Las pantallas eran claras, pero parecían vacías |
| 29 de diciembre de 2026 | Nueva fase 8: catálogo de Mercadona | Permite conocer el precio actual y el formato de los productos |
| 29 de diciembre de 2026 | La lista de productos incluye sus precios, y la de tickets, su gasto por categoría | Las pantallas nuevas los muestran sin pedirlos uno a uno |
| 28 de diciembre de 2026 | La búsqueda de tiendas hace más intentos y admite posiciones aproximadas | Algunas direcciones del ticket no coinciden con las de OpenStreetMap |
| 28 de diciembre de 2026 | Categorías nuevas: «Frutos secos» y «Conservas y encurtidos» | «Dulces y aperitivos» mezclaba productos muy distintos |

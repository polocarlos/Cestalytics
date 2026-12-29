# Diseño

La primera propuesta se renovó en la fase 6 para dar más cuerpo a las pantallas.

## Idea

Una herramienta de análisis sobria que se reconoce como la de un supermercado por dos detalles:

- **Dibujos de producto.** Pequeños y propios, acompañan al nombre en todas las listas. Nunca son el protagonista.
- **Pasillos.** Las 24 categorías se reúnen en 12 pasillos, que ordenan la lista de productos.

Una franja azul marino presenta cada pantalla con su dato principal. Debajo, el contenido va en bloques blancos con un borde fino, sobre un fondo gris muy claro. No hay sombras, degradados ni bordes decorativos.

El color siempre informa. Los gráficos usan un solo azul. El rojo y el verde se reservan para las subidas y bajadas de precio, siempre con su signo o su flecha. El color de cada pasillo se limita a un filo en su rótulo y a la franja que resume cada ticket.

Los nombres de producto de las tablas son enlaces sin subrayar, para que se lean como datos.

No se usan el verde ni el logotipo de Mercadona: la app es independiente y lo dice en el pie.

## Color

| Nombre | Valor | Uso |
|---|---|---|
| Blanco | `#FFFFFF` | Bloques de contenido |
| Suelo | `#F3F5F8` | Fondo de la página |
| Escarcha | `#F3F7FC` | Fila bajo el cursor |
| Tinta | `#12263F` | Texto |
| Pizarra | `#4C5F77` | Texto secundario |
| Azul marino | `#1A2D49` | Cabecera |
| Azul lineal | `#1B4F9C` | Enlaces y acciones |
| Azul de datos | `#4A6A94` | Barras y líneas de los gráficos |
| Rojo y verde | `#A3342B`, `#1F6B4C` | Subidas y bajadas de precio |
| Azul claro | `#2E9CCB` | Banda del importe habitual |

Estados, siempre con icono y texto: error `#B3402E` y aviso `#8A5A00`.

Los colores de los pasillos están en `frontend/src/styles/tokens.css`. Doce colores no se distinguen bien con daltonismo, así que siempre hay una lista o un detalle con los nombres.

Las pruebas de navegador comprueban el contraste AA en todas las pantallas.

## Dibujos

Son propios y muy simples: un envase o un alimento por categoría, con el color de su pasillo. Algunas palabras del nombre concretan el dibujo, como «tomate» o «huevos». Si no se reconoce ninguna, se usa uno genérico, como una zanahoria con una manzana. No se usan fotos de productos.

## Tipografía

**Archivo**, en una sola familia incluida en la app. La versión estrecha se usa en los precios grandes, los títulos y los rótulos; la normal, en el resto. Las columnas de importes usan cifras de ancho fijo y se alinean a la derecha.

Los nombres se muestran en minúscula normal («Tomate ensalada»). El original del ticket queda en el detalle.

## Pantallas

Navegación: Resumen, Productos, Cesta, Precios, Mapa, Tickets. El botón «Subir tickets» está siempre visible.

```
Resumen
┌───────────────────────────────────────────────────────────┐
│ Cestalytics   Resumen Productos Cesta Precios …    [Subir]│
│ En noviembre gastaste                                     │
│ 184,20 € en 7 compras          ▂ ▅ ▃ ▆ ▄ ▇ ▅ ▃  por mes   │
├─────────────────────────────┬─────────────────────────────┤
│ Lo que más ha subido        │ Lo que más ha bajado        │
│ Café    ⌐⌐  4,45 €  +50,8 % │ Aceite  ⌐⌐  4,95 €  −43,4 % │
├─────────────────────────────┼─────────────────────────────┤
│ En qué se va el dinero      │ Tu compra y el IPC          │
│ Carne   ▇▇▇▇▇▇▇      18,5 % ├─────────────────────────────┤
│ Pescado ▇▇▇▇         10,0 % │ Últimas compras             │
└─────────────────────────────┴─────────────────────────────┘

Productos
┌───────────────┬───────────────────────────────────────────┐
│ Todos         │ Carne                            786,32 € │
│ Carne       4 │ Producto  Evolución  Cambio  Precio Gasto │
│ Pescado     2 ├───────────────────────────────────────────┤
│ Despensa    8 │ Pescado                          426,55 € │
└───────────────┴───────────────────────────────────────────┘

Tickets
┌──────────────────────────────┬────────────────────────────┐
│ 27 dic  11 productos  42,65 €│ El ticket elegido,         │
│ 19 dic  16 productos  52,68 €│ con su IVA y sus acciones  │
└──────────────────────────────┴────────────────────────────┘
```

Las cifras son inventadas.

En una bandeja de peso variable, la etiqueta dice «Unos 5,10 € por bandeja, normalmente entre 4,40 y 5,80 €».

- **Filtros de productos:** un solo directorio de dos niveles. Al elegir un pasillo se abren sus categorías. En móvil es un desplegable. Arriba quedan la búsqueda y el filtro de precios que han subido o bajado.
- **Productos:** con todos los pasillos a la vista se enseñan 8 productos de cada uno. Al elegir uno, buscar o filtrar, se ven todos.
- **Tickets en móvil:** la lista y el ticket son pantallas separadas.
- **Sin datos:** dos acciones, «Subir tickets» y «Probar con datos de ejemplo».
- **Subida:** arriba, los ficheros con problemas y qué hacer con cada uno. Después, una tabla con los tickets importados: fecha, supermercado, productos y total. Los repetidos van plegados al final.
- **Modo demo:** aviso fijo con la acción «Salir de la demo».

## Gráficos

| Dato | Forma |
|---|---|
| Precio de un producto | Línea **escalonada** con un punto por compra. No se inventan valores intermedios |
| Importe de una bandeja variable | Puntos sin unir, con la banda del importe habitual |
| Precio en la lista de productos | La misma línea en miniatura, con el cambio escrito al lado |
| Gasto mensual | Barras en azul claro, con el último mes en blanco |
| Gasto por pasillo | Barras horizontales ordenadas |
| Gasto por categoría | Barras horizontales ordenadas, en un solo azul |
| Evolución por categoría | Pequeños gráficos repetidos con la misma escala, no una pila de 16 colores |
| Índice personal e IPC | Dos líneas que parten de 100: continua la propia, discontinua la oficial |
| Una compra en otra fecha | Recuadros con área proporcional al precio, que crecen o encogen al mover el mes |
| Compras por tienda | Círculos en el mapa, con área proporcional a las compras, y lista equivalente debajo |

No hay dobles ejes. Los meses sin tickets aparecen vacíos, con la nota «sin tickets», porque no equivalen a gasto cero. Cada gráfico tiene detalle al pasar el cursor y vista de tabla.

## Mínimos

Uso completo con teclado, foco visible, respeto por la reducción de movimiento, funcionamiento desde 360 px y nivel WCAG AA. El modo oscuro queda para después de la v1.

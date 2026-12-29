# Diseño

La primera propuesta se renovó en la fase 6 para dar más cuerpo a las pantallas.

## Idea

El elemento reconocible es la **etiqueta de lineal**: la tarjeta de precio que hay en la estantería del supermercado, con nombre, precio grande y precio por kilo. Encabeza la ficha de cada producto y es el lenguaje de la app para hablar de precios.

A su alrededor, la app se organiza como el supermercado:

- **Estante.** Los productos se apoyan en una barra azul y su etiqueta cuelga debajo. Es amarilla, como las de oferta, solo si el precio ha bajado.
- **Pasillos.** Las 23 categorías se reúnen en 12 pasillos. Cada uno tiene un color, un rótulo y sus productos.
- **Ticket.** Las compras se muestran como un ticket de papel, con el borde dentado.

Una franja azul presenta cada pantalla. Debajo, el contenido va en bloques blancos sobre un suelo gris azulado, sin sombras ni degradados.

El color siempre informa: de un pasillo, de una bajada de precio o del último mes. La cabecera es sobria, sin colores de acento, y los de los pasillos van apagados. Solo los dibujos usan su color completo. Nunca es el único indicio, porque el nombre o la cifra están escritos al lado.

No se usan el verde ni el logotipo de Mercadona: la app es independiente y lo dice en el pie.

## Color

| Nombre | Valor | Uso |
|---|---|---|
| Blanco | `#FFFFFF` | Bloques de contenido |
| Suelo | `#E6EDF5` | Fondo de la página |
| Escarcha | `#F3F7FC` | Fila bajo el cursor |
| Tinta | `#12263F` | Texto |
| Pizarra | `#4C5F77` | Texto secundario |
| Azul marino | `#1A2D49` | Cabecera y estantes |
| Azul lineal | `#1B4F9C` | Enlaces, acciones y dato principal |
| Amarillo etiqueta | `#F3D264` | Etiquetas con bajada de precio y ticket elegido |
| Azul claro | `#2E9CCB` | Banda del importe habitual |

Estados, siempre con icono y texto: error `#B3402E` y aviso `#8A5A00`.

Los colores de los pasillos están en `frontend/src/styles/tokens.css`. Todos admiten texto blanco encima. Doce colores no se distinguen bien con daltonismo, así que siempre hay una lista o un detalle con los nombres.

Las pruebas de navegador comprueban el contraste AA en todas las pantallas.

## Dibujos

Son propios y muy simples: un envase o un alimento por categoría, con el color de su pasillo. Algunas palabras del nombre concretan el dibujo, como «tomate» o «huevos». Si no se reconoce ninguna, se usa uno genérico, como una caja de fruta. No se usan fotos de productos.

## Tipografía

**Archivo**, en una sola familia incluida en la app. La versión estrecha se usa en los precios grandes, los títulos y los rótulos; la normal, en el resto. Las columnas de importes usan cifras de ancho fijo y se alinean a la derecha.

Los nombres se muestran en minúscula normal («Tomate ensalada»). El original del ticket queda en el detalle.

## Pantallas

Navegación: Resumen, Productos, Cesta, Mapa, Tickets. El botón «Subir tickets» está siempre visible.

```
Resumen
┌───────────────────────────────────────────────────────────┐
│ Cestalytics   Resumen Productos Cesta Mapa Tickets [Subir]│
│ En noviembre gastaste                                     │
│ 184,20 € en 7 compras          ▂ ▅ ▃ ▆ ▄ ▇ ▅ ▃  por mes   │
│ Periodo ▾                                                 │
├──────────────────────────────────────┬────────────────────┤
│ Lo que más ha subido                 │ Tu última compra   │
│   ▟▙      ▟▙      ▟▙      ▟▙         │ Tomate      2,95 € │
│ ━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━      │ Pan         0,60 € │
│  4,45 €  2,40 €  3,60 €  2,29 €      │ - - - - - - - - -  │
│ Lo que más ha bajado                 │ Total       3,55 € │
├──────────────────────────────────────┴────────────────────┤
│ En qué se va el dinero: un bloque por pasillo             │
└───────────────────────────────────────────────────────────┘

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

- **Productos:** con todos los pasillos a la vista se enseñan 8 productos de cada uno. Al elegir uno, buscar o filtrar, se ven todos.
- **Tickets en móvil:** la lista y el ticket son pantallas separadas.
- **Sin datos:** dos acciones, «Subir tickets» y «Probar con datos de ejemplo».
- **Subida:** una fila por fichero con su resultado. Los errores quedan arriba.
- **Modo demo:** aviso fijo con la acción «Salir de la demo».

## Gráficos

| Dato | Forma |
|---|---|
| Precio de un producto | Línea **escalonada** con un punto por compra. No se inventan valores intermedios |
| Importe de una bandeja variable | Puntos sin unir, con la banda del importe habitual |
| Precio en la lista de productos | La misma línea en miniatura, con el cambio escrito al lado |
| Gasto mensual | Barras en azul claro, con el último mes en blanco |
| Gasto por pasillo | Bloques con el ancho proporcional al gasto |
| Gasto por categoría | Barras horizontales ordenadas, con el color del pasillo |
| Evolución por categoría | Pequeños gráficos repetidos con la misma escala, no una pila de 16 colores |
| Compras por tienda | Círculos en el mapa, con área proporcional a las compras, y lista equivalente debajo |

No hay dobles ejes. Los meses sin tickets aparecen vacíos, con la nota «sin tickets», porque no equivalen a gasto cero. Cada gráfico tiene detalle al pasar el cursor y vista de tabla.

## Mínimos

Uso completo con teclado, foco visible, respeto por la reducción de movimiento, funcionamiento desde 360 px y nivel WCAG AA. El modo oscuro queda para después de la v1.

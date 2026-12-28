# Diseño

La skill Frontend Design está instalada y se ha usado para esta propuesta.

## Idea

El elemento reconocible es la **etiqueta de lineal**: la tarjeta de precio que hay en la estantería del supermercado, con nombre, precio grande y precio por kilo. Encabeza la ficha de cada producto y es el lenguaje de la app para hablar de precios. En el resumen, las etiquetas cuelgan de una barra azul que recuerda al borde de la estantería. Todo lo demás es discreto.

No se usan el verde ni el logotipo de Mercadona: la app es independiente y lo dice en el pie.

## Color

| Nombre | Valor | Uso |
|---|---|---|
| Blanco | `#FFFFFF` | Fondo principal |
| Escarcha | `#F3F7FC` | Zonas secundarias |
| Tinta | `#12263F` | Texto |
| Pizarra | `#52657D` | Texto secundario |
| Azul lineal | `#1B4F9C` | Acciones y dato principal |
| Azul claro | `#2E9CCB` | Segunda serie, como el periodo anterior |

Estados, siempre con icono y texto: error `#B3402E` y aviso `#8A5A00`.

Se ha comprobado que los textos superan un contraste de 5:1 sobre ambos fondos. La pareja de azules pasa el validador de la skill de gráficos, incluidas las pruebas de daltonismo.

## Tipografía

**Archivo**, en una sola familia incluida en la app. La versión estrecha se usa en los precios grandes de la etiqueta y la normal, en el resto. Las columnas de importes usan cifras de ancho fijo y se alinean a la derecha.

Los nombres se muestran en minúscula normal («Tomate ensalada»). El original del ticket queda en el detalle.

## Pantallas

Navegación: Resumen, Productos, Cesta, Mapa, Tickets. El botón «Subir tickets» está siempre visible.

```
Resumen
┌───────────────────────────────────────────────────────────┐
│ Cestalytics   Resumen Productos Cesta Mapa Tickets [Subir]│
├───────────────────────────────────────────────────────────┤
│ Periodo ▾                                                 │
│ En noviembre gastaste 184,20 € en 7 compras               │
│ ▂ ▅ ▃ ▆ ▄ ▇ ▅ ▃   gasto por mes                           │
├──────────────────────────────┬────────────────────────────┤
│ Lo que más ha subido         │ Primera necesidad: 61 %    │
│ Lo que más ha bajado         │ Ver qué incluye            │
└──────────────────────────────┴────────────────────────────┘

Producto
┌──────────────────────┐
│ Tomate ensalada      │   Precio por kilo
│ 2,19 €/kg            │        ┌────
│ Última compra: 3 nov │   ─────┘    └──────
└──────────────────────┘   Compras: fecha, tienda, precio
```

Las cifras son inventadas.

En una bandeja de peso variable, la etiqueta dice «Unos 5,10 € por bandeja, normalmente entre 4,40 y 5,80 €».

- **Sin datos:** dos acciones, «Subir tickets» y «Probar con datos de ejemplo».
- **Subida:** una fila por fichero con su resultado. Los errores quedan arriba.
- **Modo demo:** aviso fijo con la acción «Salir de la demo».

## Gráficos

| Dato | Forma |
|---|---|
| Precio de un producto | Línea **escalonada** con un punto por compra. No se inventan valores intermedios |
| Importe de una bandeja variable | Puntos sin unir, con la banda del importe habitual |
| Gasto mensual | Barras en un solo azul |
| Gasto por categoría | Barras horizontales ordenadas |
| Evolución por categoría | Pequeños gráficos repetidos con la misma escala, no una pila de 16 colores |
| Compras por tienda | Círculos en el mapa, con área proporcional a las compras, y lista equivalente debajo |

No hay dobles ejes. Los meses sin tickets aparecen vacíos, con la nota «sin tickets», porque no equivalen a gasto cero. Cada gráfico tiene detalle al pasar el cursor y vista de tabla.

## Mínimos

Uso completo con teclado, foco visible, respeto por la reducción de movimiento, funcionamiento desde 360 px y nivel WCAG AA. El modo oscuro queda para después de la v1.

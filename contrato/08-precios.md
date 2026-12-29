# Precios en el tiempo

Dos preguntas distintas: cuánto ha subido lo que compras a menudo y cuánto habría costado una compra concreta en otra fecha.

## Índice de precios personal

**Qué productos entran.** Alimentos y bebidas sin alcohol comprados en más de 5 fechas distintas. Quedan fuera las bandejas de peso variable, porque el ticket no dice cuánto pesan. Hacen falta al menos 10 productos.

**Cuándo empieza.** El primer mes en el que se conocen los precios de tres cuartas partes de los productos de la cesta más completa. Ese mes vale 100.

**Cómo se calcula.** Cada mes se compara el precio medio de cada producto con el anterior:

1. El peso de un producto es lo gastado en él desde el inicio. No cambia de un mes a otro.
2. Los cambios se combinan con una media geométrica ponderada. Con una media normal, una oferta que empieza y termina dejaría el índice más alto que antes.
3. Si un mes no se compra un producto, se mantiene su último precio durante 3 meses como máximo. Después deja de contar.
4. Cuando se vuelve a comprar, entra con todo el cambio acumulado. Si no, esa subida se perdería.

**Qué se muestra.** El cambio total, su comparación con el IPC hasta el último mes publicado, los productos que más influyen y qué parte del gasto cubre el cálculo.

**Resultado con los 196 tickets reales.** Entran 61 de los 573 productos, con el 36,4 % del gasto. Por eso la app habla de «compra habitual» y no de toda la cesta.

## IPC

Es el índice nacional de alimentos y bebidas no alcohólicas del INE, serie IPC290755. Para el resto de productos se usa el índice general, IPC290751.

Los datos van en `backend/app/services/cpi.json`, así que la app no se conecta a Internet. Se actualizan con `uv run python -m scripts.update_cpi`, que comprueba que la serie sigue siendo la misma. El INE publica cada mes a mediados del siguiente.

## La misma compra, en otra fecha

Se elige un ticket propio o productos al azar por un total de 40 a 50 €, y un mes. Las cantidades no cambian y cada formato se compara solo consigo mismo (ver [05-parsers.md](05-parsers.md)). El precio de cada línea sale, por este orden:

1. **Pagado.** Lo que costó ese producto en el mes con compras más cercano, si está a 3 meses como máximo. También si costaba lo mismo antes y después de esa fecha.
2. **Estimado.** El precio más cercano, corregido con el IPC. Se marca con «≈». Las bandejas de peso variable siempre se estiman.

Cada producto es un recuadro con un área proporcional a su precio. Crece o encoge dentro de un hueco fijo, y una línea fina marca su tamaño original. Una tabla da los mismos datos en texto.

**Límite.** En los tickets reales, algo menos de la mitad del importe usa precios pagados; el resto son estimaciones. La pantalla dice siempre qué parte es de cada tipo.

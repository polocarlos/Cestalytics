# Modelo de datos

## Convenciones

- Dinero en **céntimos enteros** y cantidades en **milésimas enteras**. Sin decimales flotantes.
- Fecha y hora locales, tal como aparecen en el ticket.
- Todo dato no impreso en el ticket lleva su procedencia.

## Tablas

### `stores`
`id`, `chain`, `store_code`, `name`, `address`, `postal_code`, `city`, `lat`, `lon`, `location_source` (`nominatim`, `approximate` o `manual`), `geocoded_at`

`name` es el nombre corto que dan los tickets sin dirección; en ese caso, `address`, `postal_code` y `city` están vacíos.

Única por `chain` + `store_code`. Si la dirección varía entre tickets, se conserva la más reciente.

### `receipts`
`id`, `store_id`, `kind` (`purchase` o `refund`), `receipt_number`, `purchased_at`, `total_cents`, `refund_of_number`, `sanitized_text`, `parser_name`, `parser_version`, `status` (`ok`, `needs_review` o `accepted`), `review_reason`, `imported_at`

### `imported_files`
`id`, `file_name`, `file_sha256`, `receipt_id`, `imported_at`

Registro de los PDF agregados. Un ticket puede tener varios ficheros si se subió con nombres distintos. Solo se anotan los que contienen un ticket válido.

### `receipt_lines`
`id`, `receipt_id`, `position`, `alias_id`, `quantity_milli`, `unit` (`unit` o `kg`), `unit_price_cents`, `unit_price_source` (`printed` o `computed`), `amount_cents`, `vat_rate_bp`, `vat_source`

`vat_rate_bp` guarda el tipo en centésimas de punto (7,5 % = 750), y puede ser nulo.

### `receipt_vat`
`receipt_id`, `rate_bp`, `base_cents`, `tax_cents`. Es siempre dato impreso.

### `products`
`id`, `chain`, `display_name`, `category_id`, `category_source` (`rule`, `manual` o `ai`), `variable_weight`, `variable_weight_source` (`rule` o `manual`)

### `product_aliases`
`id`, `chain`, `raw_name`, `product_id`. Única por `chain` + `raw_name`. Cada línea apunta al nombre impreso y cada nombre, a un producto. Unir productos solo cambia el segundo enlace, y por eso se puede deshacer.

### `categories`
`id`, `key`, `name`, `group_name`, `is_essential`, `sort_order`

`key` identifica la categoría en el fichero de reglas. `group_name` reúne varias en un mismo grupo, como «Pan» y «Bollería y galletas».

### `catalog_downloads`
`revision`, `published_at`, `downloaded_at`. Como mucho, una fila.

### `catalog_products`
`id` (el de Mercadona), `name`, `section`, `packaging`, `price_cents`, `reference_price_cents`, `reference_unit`, `size_milli`, `size_unit`, `pack_count`, `vat_rate_bp`, `is_approximate`, `is_available`

### `catalog_matches`
`product_id`, `catalog_id`, `source` (`rule` o `manual`). Sin `catalog_id`, el usuario ha dicho que el producto no está en el catálogo.

### `catalog_candidates`
`product_id`, `position`, `catalog_id`. Parejas posibles de los productos por confirmar.

## Procedencia del IVA de una línea

| Valor | Significado | En la interfaz |
|---|---|---|
| `proven` | Único reparto compatible con el propio ticket | Sin marca |
| `inferred` | Aprendido de otros tickets y compatible con este | «Deducido» |
| `catalog` | Tomado del catálogo de Mercadona y compatible con el ticket | «Deducido» |
| `null` | No se sabe | «Sin determinar» |

Los totales de IVA se calculan siempre con `receipt_vat`. Los análisis basados en líneas indican qué parte es deducida o sin determinar.

## Duplicados

Un ticket nunca cuenta dos veces. Se comprueba en este orden:

1. **Mismo contenido** (`file_sha256`): es el mismo fichero, aunque tenga otro nombre.
2. **Mismo número de factura:** es el mismo ticket en otro PDF. Se anota el nuevo nombre y no se crea otra compra.

El nombre se guarda y se muestra («Ya lo agregaste el 3 de noviembre como …»), pero **no decide por sí solo**. Los nombres de Mercadona contienen la fecha y el importe: dos compras iguales del mismo día podrían coincidir, y un fichero renombrado pasaría por nuevo.

Al borrar un ticket se borran sus nombres del registro, de modo que se puede volver a subir.

## Reglas

- Las líneas suman el total de la factura; si no, `needs_review`.
- Las bases más las cuotas suman el total; si no, `needs_review`.
- Las devoluciones restan gasto y no cuentan como compra ni como observación de precio.
- Borrar un ticket borra sus líneas y su IVA. Las correcciones de productos se conservan.
- «Borrar todos los datos» lo elimina todo, incluidas tiendas y correcciones.

# Varios supermercados

Cestalytics admite tickets digitales de **Mercadona** y **Consum**. Lo propio de cada uno está aislado, para que añadir otro no obligue a tocar el resto.

## Qué define a un supermercado

Una entrada en `backend/app/parsers/registry.py` con:

- su nombre;
- su parser, que convierte el texto del ticket en datos;
- si tiene un catálogo de productos que se pueda descargar. Hoy, solo Mercadona.

La web pide esa lista a la API y no nombra supermercados en su lógica. Si solo hay tickets de uno, no aparece ningún filtro y la aplicación se ve igual que antes.

## Cómo se combinan

| | Con varios supermercados |
|---|---|
| Gasto, categorías e IVA | Se suman, y se pueden ver por separado |
| Productos | Separados. «Barra de pan» de dos cadenas son dos productos |
| Índice de precios | Uno solo: cada producto se compara consigo mismo |
| Catálogo | Solo para los productos de Mercadona |

El supermercado elegido se mantiene al cambiar de pantalla, igual que el periodo. En Precios no se aplica, porque el índice describe la compra completa.

**Comparar precios entre cadenas queda fuera.** Exige saber qué productos son equivalentes, y los nombres abreviados no bastan.

## Diferencias entre los tickets

| | Mercadona | Consum |
|---|---|---|
| Dirección de la tienda | Sí | No: solo un nombre corto. Se sitúa a mano en el mapa |
| Nombre del producto | Abreviado | Abreviado y cortado a unos 19 caracteres |
| Producto al peso | Peso, precio por kilo e importe | Peso e importe. El precio por kilo se calcula |
| Producto anulado | En un ticket de devolución | En una línea negativa |
| Donaciones | No observadas | Aparte del total. No cuentan como gasto |
| Datos personales | Tarjeta | Tarjeta, DNI o número de socio, y quién atendió |

El número de factura de Consum es el último de la línea de la fecha. El que aparece junto a la caja es el código del empleado: se repite entre tickets, y no se conserva.

## Resultados con los 13 tickets reales de Consum

- Los 13 se importan y cuadran al céntimo, también el IVA.
- Ningún dato personal llega a la base de datos.
- El 100 % del gasto, redondeado, tiene categoría. Las reglas se han ajustado con estos mismos tickets, así que con otros será algo menos.
- Las reglas nuevas no cambian la categoría de ningún producto de Mercadona.

Son pocos tickets, de tres tiendas y dos meses: no se ha visto ninguna devolución completa ni cupones de descuento. Una línea desconocida deja el ticket «por revisar».

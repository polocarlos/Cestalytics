# Hallazgos en los PDF

> La v1 solo cubría Mercadona. Consum se añadió en la fase 10: ver [11-supermercados.md](11-supermercados.md).

Se han analizado los 209 tickets disponibles: 196 de Mercadona y 13 de Consum. La lectura se hizo con un prototipo desechable que no forma parte del proyecto.

## Resumen

- Los tickets de Mercadona van de marzo de 2024 a diciembre de 2026.
- Los 13 tickets de Consum van del 3 de octubre al 5 de diciembre de 2026: unos dos meses, no 30 días.
- Todos los tickets contienen texto, así que no hace falta OCR.
- En los 209 tickets, la suma de las líneas coincide al céntimo con el total, y el desglose de IVA también.
- No hay ningún ticket repetido.
- `pdfplumber` y `PyMuPDF` extraen los mismos caracteres en los 209 tickets.

## Qué se puede extraer

| Dato | Mercadona | Consum |
|---|---|---|
| Fecha y hora | Sí | Sí |
| Identificador de tienda | Sí, los 4 primeros dígitos de la factura | Sí, código de tienda |
| Dirección | Sí, con código postal y municipio | **No**: solo un nombre corto de tienda y el teléfono |
| Producto | Sí, abreviado | Sí, abreviado y cortado a unos 19 caracteres |
| Unidades | Sí | Sí |
| Precio unitario | Impreso si hay más de una unidad; con una, es el importe | Igual |
| Peso y €/kg de productos pesados en caja | Ambos impresos | Solo el peso; el €/kg se calcula |
| Total | Sí | Sí |
| IVA por tipo | Base y cuota | Base, cuota e importe |
| **IVA de cada producto** | **No** | **No** |
| Devoluciones | Ticket propio que cita la factura original | Línea negativa dentro del ticket |
| Donaciones | No observadas | Sí, aparte del total de la factura |

## Qué no se puede saber

- **Marca, formato y código de barras.** No aparecen, salvo que el nombre incluya alguna pista. No se podrá detectar si un envase se reduce manteniendo el precio.
- **Peso de las bandejas ya envasadas.** Un filete de peso variable aparece como «1 unidad». Su importe cambia por el peso, no necesariamente por el precio.
- **Equivalencias entre cadenas.** De 573 nombres en Mercadona y 133 en Consum, solo 8 se escriben igual. Al revisar la lista a mano, unos 55 de los 133 tienen un equivalente claro, como «Q.MOZZARELLA FRESCA» y «MOZZARELLA FRESCA». Compararlos es viable, pero exige una tabla de equivalencias.
- **Compras sin ticket digital.** El gasto mostrado es el de los tickets subidos, no todo el gasto.

## Variantes que el parser debe soportar

1. Mercadona tiene dos cabeceras de tabla y dos tablas de IVA, según la época.
2. El producto pesado ocupa dos líneas en Mercadona: nombre, y después peso, €/kg e importe.
3. La misma tienda aparece con direcciones escritas de varias formas: 41 cabeceras para 18 tiendas. El código de tienda las unifica sin ambigüedad.
4. El teléfono puede faltar.
5. Hay símbolos `€` mal codificados en algunos tickets.
6. Consum intercala líneas de «Acumula al cheque» que no son productos.
7. Los tipos de IVA vistos son 0, 2, 4, 5, 7,5, 10 y 21 %, porque las rebajas temporales de alimentos cayeron dentro del periodo.

## IVA por producto

El ticket no lo indica, pero da el importe de cada tipo. Eso permite buscar qué repartos de productos cuadran al céntimo. Si un producto tiene el mismo tipo en todos los repartos posibles, su IVA queda demostrado.

Resultado del método sencillo de [05-parsers.md](05-parsers.md) en los 195 tickets de compra de Mercadona:

| Procedencia | Líneas |
|---|---|
| Demostrado con el propio ticket | 47 % (869 de 1.862) |
| Deducido con otros tickets cercanos | 43 % (807) |
| Sin resolver | 10 % (186) |

Todo el cálculo tarda alrededor de 1 segundo. Algunos productos cambiaron de tipo con el tiempo, por lo que la deducción tiene en cuenta la fecha.

## Evolución de precios

- 184 productos de Mercadona aparecen en al menos 3 fechas. Son los que darán gráficas con sentido.
- De los 85 productos vendidos por unidad con 5 observaciones o más, 11 no repiten nunca el precio entre compras seguidas. Los demás sí, así que la separación es clara.
- Esos 11 son sobre todo bandejas de carne, setas y fruta. El importe varía entre un 2 y un 10 % de una compra a otra, salvo en los limones, que llegan al 20 %.
- La frambuesa está entre ellos aunque quizá se venda a precio por envase: con el ticket no se puede distinguir.

## Datos personales presentes

Los tickets incluyen los últimos dígitos de la tarjeta y códigos de autorización. Los de Consum añaden el número de socio o parte del DNI y el nombre de quien atiende en caja. **Nada de esto se guarda.** Las tiendas habituales también son sensibles, porque revelan por dónde se mueve una persona.

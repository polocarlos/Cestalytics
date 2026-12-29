# Catálogo de Mercadona

Completa los productos de los tickets con su nombre, su formato y su precio actual.

## Origen

[datania](https://github.com/datania/mercadona-catalog) publica cada lunes en Hugging Face una copia de la tienda online de Mercadona: unos 4.400 productos. Es un proyecto ajeno a Mercadona, y la API de la que sale no es oficial.

La copia lleva la etiqueta MIT, pero los datos son de Mercadona. Por eso **el repositorio no incluye el catálogo ni sus fotos**: cada usuario lo descarga si quiere.

## Descarga

- Solo al pulsar el botón. Sin él, la aplicación funciona igual.
- Se baja entero: 152 ficheros, unos 9 MB y unos 10 segundos. Quien lo sirve no puede saber qué productos interesan.
- Si la versión publicada es la que ya se tiene, no se descarga nada más.
- Se guarda completo o no se guarda. Un fallo, un formato distinto o un catálogo demasiado pequeño dejan el anterior como estaba.

## Emparejamiento

El ticket abrevia los nombres y no lleva código de barras. Cada candidato se puntúa con:

1. **Palabras.** Se reconocen abreviaturas («MOLID», «CHOC»), plurales y erratas. Las palabras raras pesan más que las comunes.
2. **Precio.** Suma si coincide con el de la última compra y resta si es muy distinto. En las bandejas de peso variable cuenta menos.
3. **Sección**, que debe encajar con la categoría.
4. **Formato**, si el ticket lo dice: «PACK 3», «X6», «500 GR».

La pareja se acepta sola si explica casi todo el nombre, el precio es parecido y destaca sobre la segunda. Si no, se proponen hasta tres y decide el usuario. Lo que decide nunca se recalcula, ni al actualizar el catálogo.

**Resultado con los 573 productos reales**

| | Productos | Parte del gasto |
|---|---|---|
| Pareja automática | 331 (58 %) | 60 % |
| Por confirmar | 143 (25 %) | 27 % |
| Sin candidatos | 99 (17 %) | 13 % |

El IVA del catálogo coincide en 193 de las 194 parejas automáticas que se pueden comprobar con los tickets, y no se usa para emparejar. No demuestra que cada pareja sea correcta, porque muchos productos parecidos comparten tipo. En una revisión a mano de 70 no se vio ningún error evidente.

## Para qué se usa

- **Ficha de producto:** nombre, formato, precio actual y cambio desde la última compra. El cambio no se muestra en productos al peso.
- **IVA:** completa las líneas sin determinar de las compras del periodo fiscal actual, si el ticket sigue cuadrando. Se marca como dato deducido. En los tickets reales quedan 155 líneas sin determinar, en lugar de 188.
- **Tamaños:** si el catálogo vende dos tamaños con el mismo nombre y a los precios pagados, se tratan como formatos distintos.

El índice de precios no usa el catálogo: solo cuenta lo que se ha pagado.

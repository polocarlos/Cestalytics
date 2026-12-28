# Añadir un supermercado

Cada supermercado tiene su propio parser: un módulo que recibe el texto de un ticket y devuelve datos. No toca ficheros ni la base de datos, así que se puede desarrollar y probar por separado.

## 1. Mira el texto de tus tickets

Desde `backend/`, muestra el texto tal como lo verá el parser:

```bash
uv run python -c "import pdfplumber, sys; print(pdfplumber.open(sys.argv[1]).pages[0].extract_text())" ticket.pdf
```

Si no sale nada, el PDF está escaneado y todavía no se puede leer.

Comprueba varios tickets y anota cómo aparecen los productos por peso, varias unidades, devoluciones, descuentos y el IVA.

## 2. Crea ejemplos inventados

Añade a `backend/tests/sample_receipts.py` un texto por cada variante. Copia la estructura, pero **cambia tiendas, productos, importes y números**. No subas nunca un ticket real.

## 3. Escribe el parser

Crea `backend/app/parsers/nombre.py` con una clase que cumpla `ReceiptParser`, definida en `backend/app/parsers/base.py`:

- `matches(text)`: indica si el ticket es de este supermercado. Lo más fiable es buscar su NIF.
- `parse(text)`: devuelve un `ParsedReceipt` o lanza `ReceiptFormatError`.

`backend/app/parsers/mercadona.py` sirve de modelo. Ten en cuenta:

- El dinero va en céntimos y las cantidades, en milésimas, siempre como enteros.
- `store_code` debe identificar la tienda aunque su dirección se escriba de otra forma.
- `receipt_number` debe ser único en cada tienda: es lo que evita contar un ticket dos veces.
- Las líneas de producto que no entiendas van en `unrecognized_lines`. No las ignores.
- `sanitized_text` solo puede contener datos permitidos. Descarta tarjeta, teléfono, número de socio, DNI y nombres de personas.

## 4. Regístralo

Añade una instancia a `PARSERS`, en `backend/app/parsers/registry.py`. Actualiza también el mensaje «No parece un ticket de Mercadona», en `backend/app/services/importer.py`, y los textos de la web que nombran a Mercadona.

## 5. Pruébalo

Como mínimo, comprueba para cada variante que:

- los productos y el IVA suman el total;
- volver a leer el texto saneado da el mismo resultado;
- el texto saneado no contiene datos personales.

`backend/tests/test_mercadona_parser.py` ya incluye estas pruebas y puedes partir de ellas.

Los productos nuevos se clasifican con `backend/app/categorization/catalog.toml`. Añade las palabras que falten, siempre genéricas.

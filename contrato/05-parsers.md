# Parsers, IVA y categorías

## Interfaz

```python
class ReceiptParser(Protocol):
    name: str
    version: str
    def matches(self, text: str) -> bool: ...
    def parse(self, text: str) -> ParsedReceipt: ...
```

Los parsers reciben texto y devuelven datos, sin tocar la base de datos ni el PDF. Para añadir un supermercado se crea un módulo, se registra y se aportan ejemplos ficticios.

## Importación

1. Comprobar tamaño y formato.
2. Extraer el texto. Si no hay, es un documento escaneado: se rechaza con el aviso «Este PDF parece escaneado y todavía no se puede leer. Sube el ticket digital original».
3. Elegir el parser por el NIF y la estructura del ticket. Si ninguno coincide, error «No parece un ticket digital de Mercadona o Consum». Así se rechaza cualquier otro documento.
4. Leer, validar las sumas y buscar duplicados.
5. Guardar todo en una transacción.
6. Clasificar productos y calcular el IVA por línea.

Una línea no reconocida dentro de la tabla de productos nunca se ignora: deja el ticket «por revisar» y se muestra al subirlo. No se guarda: en el texto saneado queda una marca en su lugar, porque podría contener cualquier dato.

## IVA por producto

Cuatro pasos, sin repeticiones ni búsquedas abiertas:

1. **Demostrar.** Con los importes de cada tipo se comprueba qué repartos de líneas cuadran al céntimo. Las líneas con un único tipo posible quedan `proven`. Las del mismo nombre comparten tipo.
2. **Deducir.** Para el resto se mira la prueba anterior y la posterior más cercanas del mismo producto, dentro del mismo periodo fiscal. Si no se contradicen, se fija ese tipo y se repite el paso 1 **una sola vez**. Lo obtenido es `inferred`. Si el ticket deja de cuadrar, se descarta la deducción.
3. **Consultar el catálogo.** Si se ha descargado, se prueba el tipo que indica para las compras del periodo fiscal actual, con la misma condición: el ticket debe seguir cuadrando.
4. **Parar.** Lo que quede se muestra como «Sin determinar». No se inventa un tipo.

Periodos fiscales, según los tipos observados: hasta septiembre de 2024 (0 y 5 %), de octubre a diciembre de 2024 (2 y 7,5 %) y desde enero de 2025 (4 y 10 %). El aceite de oliva cambió además el 1 de julio de 2024, así que esa fecha también separa periodos. Las fechas proceden de los Reales Decretos-ley 20/2022 y 4/2024; las de 2024 se han contrastado con la Agencia Tributaria.

**Límite de cálculo:** los tickets con más de tres tipos y las devoluciones de varias líneas se saltan el paso 1. Con ese límite, el prototipo procesó los 195 tickets de compra en alrededor de 1 segundo, con el 90 % de las líneas resueltas.

## Precio de un producto

- La observación es el precio por unidad o por kilo. Nunca se mezclan ambas en una serie.
- Un mismo nombre puede ser una lata o un paquete de seis. Si, al ordenar los precios de un producto, uno multiplica al anterior por 1,8 o más, se tratan como **formatos distintos** y nunca se comparan entre sí. Entre 1,6 y 1,8 se exige además que los precios vayan y vengan: dos tamaños se alternan, mientras que un cambio de precio se mantiene. En los 196 tickets reales se separan 6 productos y se respetan bajadas reales, como la del aceite.
- Se necesitan 3 fechas para dibujar una evolución. Con menos, se muestra la lista de precios.

## Bandejas de peso variable

El ticket solo da el importe de la bandeja, no su peso. Como los envases suelen ser parecidos, se estudia el **importe habitual por bandeja**.

**Detección.** Un producto se marca como variable si tiene dos importes distintos el mismo día en la misma tienda, o si en 5 compras o más casi nunca repite precio entre compras seguidas: como mucho, el 5 % de las veces. El usuario puede corregirlo.

**Importe habitual.** Con al menos 5 compras y usando las 10 últimas, se muestra la mediana y el intervalo donde se espera la próxima compra en 8 de cada 10 casos.

**Cambio de precio.** Se compara el grupo de compras más reciente con el inmediatamente anterior, ambos del mismo tamaño, de 5 a 10. Solo se avisa si la diferencia es significativa al 1 %. En otro caso se dice «Sin cambio claro».

**Por qué Student y no Gauss.** Se trabaja con el logaritmo del importe, para medir cambios en porcentaje. En los datos reales las variaciones se parecen a una gaussiana (curtosis en exceso de 0,35), pero con 5 o 10 compras la dispersión es incierta. La t de Student lo tiene en cuenta. Basta una tabla con seis valores críticos, sin dependencias nuevas.

**Qué puede detectar**, según una simulación con variación gaussiana:

| Subida real | Variación del 4 % (setas), 10 + 10 compras | Variación del 9 % (solomillo), 10 + 10 compras |
|---|---|---|
| 5 % | 46 % de las veces | 7 % |
| 10 % | 99 % | 33 % |
| 20 % | 100 % | 93 % |

Con 5 + 5 compras detecta bastante menos: una subida del 10 % se ve el 66 % y el 11 % de las veces. Al comparar las 5 primeras y las 5 últimas compras de los seis productos variables con 10 o más, ninguno muestra un cambio concluyente.

**Límite.** El método supone que el peso medio no cambia. Si las bandejas pasan a ser más grandes, parecerá una subida de precio. La interfaz lo explica y nunca muestra un €/kg inventado.

## Categorías

Fruta y verdura; carne; pescado; charcutería y quesos; leche, yogures y huevos; pan y bollería; despensa; platos preparados; congelados; dulces y aperitivos; frutos secos; conservas y encurtidos; bebidas; higiene y cuidado personal; limpieza y hogar; otros. Las básicas de D2 que no coincidan con una categoría entera, como pan frente a bollería o agua frente a refrescos, serán subcategorías.

Son 16 grupos, divididos en 24 categorías. Se asignan con reglas de palabras clave en `backend/app/categorization/catalog.toml`, con prioridad de la más específica a la más general. La corrección manual siempre gana. Lo no reconocido va a «Sin clasificar», visible y ordenado por gasto para corregir primero lo que más pesa.

Las reglas del repositorio usan palabras genéricas y no una copia de la lista de la compra del autor.

## Tests

- **Públicos:** textos y PDF inventados que reproducen cada variante de [01-hallazgos.md](01-hallazgos.md). Son los únicos que ejecuta la integración continua.
- **Privados:** una prueba opcional recorre `tickets/` si existe. Solo informa de recuentos y nunca imprime contenido.
- **IVA:** casos con solución única, varias soluciones, ninguna y cambio de tipo en el tiempo.
- **Bandejas:** series simuladas con y sin subida, para comprobar que las falsas alarmas rondan el 1 %.
- **Saneado:** se comprueba que tarjeta, autorización y demás datos de pago no llegan a la base de datos.

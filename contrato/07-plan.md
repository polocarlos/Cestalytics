# Plan por fases

Cada fase termina con algo que se puede comprobar, y requiere aprobación para pasar a la siguiente.

## Fase 0. Preparación
- Corregir `.gitignore`:
  - añadir los ficheros SQLite (`*.db`, `*.sqlite3` y auxiliares);
  - limitar la regla `lib/`, que ahora también ocultaría `frontend/src/lib/`.
- Crear la estructura, las dependencias por componente, Docker, la integración continua y la licencia MIT.
- Dejar fuera del repositorio el script de Gmail y sus dependencias, que hoy ocupan `requirements.txt`. El fichero local no se borra.

**Aceptación**
- [x] `docker compose up` muestra una página y la API responde en `localhost`.
- [x] La integración continua pasa en GitHub.
- [x] `git check-ignore` confirma que tickets, bases de datos, `.env` y `config/secrets/` están excluidos.
- [x] Se ha comprobado en GitHub que el repositorio es privado.

## Fase 1. Lectura de tickets
Parsers, saneado, base de datos, duplicados e importación por la API.

**Aceptación**
- [x] Los 196 tickets reales de Mercadona se importan y cuadran al céntimo.
- [x] Un PDF que no es un ticket de Mercadona se rechaza con un mensaje claro.
- [x] Un PDF escaneado, sin texto, muestra su propio aviso.
- [x] Volver a subir todo, también con los ficheros renombrados, no crea compras nuevas.
- [x] Hay una prueba pública por cada variante conocida.
- [x] Ningún dato personal excluido aparece en la base de datos.

## Fase 2. Productos, categorías, IVA y bandejas
**Aceptación**
- [x] Todo IVA `proven` coincide con el reparto del ticket, y ningún ticket queda descuadrado al propagar.
- [x] Los cambios de tipo en el tiempo se respetan.
- [x] Al menos el 85 % del importe real tiene categoría automática. Se revisa a mano una muestra de 100 líneas, con un 95 % de aciertos o más.
- [x] El IVA de todos los tickets reales se calcula en menos de 5 segundos y se informa de la cobertura por procedencia.
- [x] En series simuladas sin cambio de precio, el aviso de las bandejas salta en torno al 1 % de los casos.

**Resultado con los 196 tickets reales**
- Categorías: 98 % del importe clasificado. En lugar de una muestra, se revisaron los 573 nombres de producto. Unos cinco son demasiado ambiguos para saber si la categoría es correcta.
- IVA: 47 % de las líneas demostrado, 43 % deducido y 10 % sin determinar. Todo el recálculo tarda alrededor de 1 segundo.
- Bandejas: 13 productos detectados. En series simuladas sin cambios, el aviso salta en menos del 2 % de los casos.

## Fase 3. Interfaz y análisis
Subida, resumen, productos, cesta, primera necesidad, tickets y correcciones.

**Aceptación**
- [x] El recorrido completo, de subir un PDF a corregir una categoría, pasa en Playwright.
- [x] Los totales de la interfaz coinciden con una consulta independiente a la base de datos.
- [x] Todo valor deducido o estimado está señalado.
- [x] Se cumplen los mínimos de [06-diseno.md](06-diseno.md).

El botón «Probar con datos de ejemplo» de la pantalla vacía se añade en la fase 5, junto con la demo.

## Fase 4. Mapa
**Aceptación**
- [x] Una tienda ya situada no genera otra petición a Nominatim.
- [x] Una tienda cuya dirección no se encuentra se puede situar a mano.
- [x] Sin conexión, el resto de la app funciona y la lista de tiendas se ve.

## Fase 5. Demo y publicación
Datos ficticios, PDF de ejemplo, README con capturas, guía para añadir supermercados y revisión final.

**Aceptación**
- [x] En un equipo limpio con Docker, siguiendo solo el README, se llega a la demo.
- [x] Todas las capturas proceden de la demo.
- [x] Se ha revisado **todo el historial** de Git, no solo la última versión, en busca de datos personales y claves.
- [x] El README indica la licencia MIT y que no hay relación con Mercadona.
- [x] El autor da el visto bueno antes de hacer público el repositorio.

Aquí termina la v1.

## Fase 6. Rediseño
Dar más cuerpo a todas las pantallas sin perder claridad ni rapidez, según [06-diseno.md](06-diseno.md).

**Aceptación**
- [x] Todas las pantallas siguen el nuevo diseño, también en móvil.
- [x] Se mantienen los mínimos: teclado, contraste AA y 360 px de ancho, comprobados en Playwright.
- [x] Los dibujos son propios. No se usan fotos ni logotipos de Mercadona.
- [x] El autor da el visto bueno con sus propios tickets.

## Fase 7. Precios en el tiempo
Índice de precios personal comparado con el IPC de alimentos, y cualquier compra con los precios de otra fecha, según [08-precios.md](08-precios.md).

**Aceptación**
- [x] Una oferta que empieza y termina deja el índice como estaba.
- [x] El índice se compara con el IPC solo hasta el último mes publicado.
- [x] Todo precio estimado está señalado y se indica qué parte del importe representa.
- [x] La app no se conecta a Internet para obtener el IPC.
- [x] Los recuadros tienen su equivalente en una tabla y se manejan con el teclado.
- [x] El autor da el visto bueno con sus propios tickets.

## Fase 8. Catálogo de Mercadona
Nombre completo, formato y precio actual de cada producto, según [09-catalogo.md](09-catalogo.md).

**Aceptación**
- [x] Sin pulsar el botón no se hace ninguna petición.
- [x] Ninguna petición revela qué productos se han comprado.
- [x] Un fallo en la descarga conserva el catálogo anterior.
- [x] Al menos el 50 % de los productos reales tiene pareja automática, y las dudosas las decide el usuario.
- [x] Toda pareja se puede corregir, y la corrección se mantiene al actualizar.
- [x] El autor da el visto bueno con sus propios tickets.

## Fase 9. Demo pública
La aplicación en Internet con compras inventadas, según [10-demo-publica.md](10-demo-publica.md).

**Aceptación**
- [x] Funciona solo con ficheros estáticos.
- [x] No admite tickets reales ni guarda datos de quien la visita.
- [x] Todas las pantallas tienen sus datos y pasan las mismas pruebas de accesibilidad.
- [x] Se publica a mano, después de pasar sus pruebas.
- [x] Está publicada en GitHub Pages.

## Fase 10. Varios supermercados
Tickets de Consum y todo lo necesario para que Mercadona sea un caso más, según [11-supermercados.md](11-supermercados.md).

**Aceptación**
- [x] Los 13 tickets reales de Consum se importan y cuadran al céntimo.
- [x] Ningún dato personal de Consum llega a la base de datos.
- [x] El gasto se suma y se puede ver por supermercado. Los productos de cada cadena van separados.
- [x] El catálogo solo aparece si hay tickets de Mercadona.
- [x] Los tickets de Mercadona ya importados dan los mismos resultados.
- [x] El autor da el visto bueno con sus propios tickets.

## Fase 11. Instalación
Instalar, actualizar y guardar copias sin conocimientos técnicos, según [12-instalacion.md](12-instalacion.md).

**Aceptación**
- [x] En Windows, un doble clic arranca la aplicación y la muestra en su propia ventana.
- [x] Una copia de seguridad recupera tickets y correcciones, también si es de una versión anterior.
- [x] Un fichero dañado o ajeno se rechaza sin cambiar nada.
- [x] En Windows funciona sin Docker ni otros programas.
- [x] Actualizar conserva los datos.
- [ ] La primera versión está publicada y se instala siguiendo solo la guía.

## Fases posteriores

El orden está aprobado. Cada fase concreta su alcance antes de empezar.

- **Fase 12. Funciones con IA:** decidir las parejas dudosas del catálogo, clasificar los productos dudosos, unir nombres y preguntar en lenguaje natural. Requiere su propio contrato.

## Riesgos

| Riesgo | Respuesta |
|---|---|
| Un supermercado cambia el formato | Validación de sumas, estado «por revisar» y versión del parser |
| El catálogo de datania deja de publicarse o cambia | La app funciona completa sin él |
| El INE cambia o retira una serie | El script comprueba el nombre antes de guardar y la app conserva el último dato |
| Confundir peso con precio | Aviso solo si el cambio es significativo, con el límite del método a la vista |
| Filtrar datos al publicar | Datos ficticios, lista de permitidos y revisión del historial |
| La clasificación manual cansa | Ordenar lo pendiente por gasto |

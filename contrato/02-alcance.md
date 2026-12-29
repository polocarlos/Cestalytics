# Alcance

## Para quién

1. Quien quiere analizar sus propios tickets en su ordenador.
2. Quien visita el repositorio y quiere evaluarlo en pocos minutos, sin tener tickets.

## Versión 1

### Subida
- Subir varios PDF a la vez, arrastrando o con selector.
- Resultado por fichero: importado, duplicado, no reconocido o con error. Cada error explica la causa y qué hacer.
- Un fichero que falla no detiene a los demás.
- Se admiten tickets de Mercadona y Consum. Los de otros supermercados se rechazan con un mensaje claro.
- Los tickets escaneados o fotografiados muestran un aviso: la v1 no los lee.
- Un ticket que no cuadra se importa marcado «por revisar» y no cuenta en los análisis hasta aceptarlo.

### Análisis
- **Resumen:** gasto por mes, número de compras y ticket medio.
- **Precios:** evolución de cada producto y mayores subidas y bajadas. Las bandejas de peso variable muestran su importe habitual y solo avisan de un cambio si es claro.
- **Cesta:** gasto por categoría y su evolución.
- **Primera necesidad:** porcentaje del gasto en categorías básicas.
- **IVA:** pagado por tipo, dato exacto del ticket.
- **Mapa:** compras por tienda. Si una dirección no se encuentra, la tienda se sitúa a mano una sola vez.
- **Ticket:** detalle con sus líneas y la procedencia de cada dato.

### Corrección y control
- Cambiar la categoría de un producto. El cambio se aplica a todas sus compras.
- Unir dos nombres que son el mismo producto, y deshacerlo.
- Marcar o desmarcar un producto como de peso variable.
- Exportar a CSV y borrar un ticket o todos los datos.

### Demo
- Botón «Probar con datos de ejemplo» en la pantalla vacía, con tiendas, productos y precios inventados.
- La demo usa otra base de datos y nunca se mezcla con los datos propios.
- PDF ficticios descargables para probar también la subida.

## Primera necesidad (D2)

No hay una definición única, así que la app enseña su criterio. Categorías básicas acordadas: fruta y verdura, pan, leche y huevos, carne, pescado, legumbres, arroz y pasta, aceite, agua e higiene básica.

No se usa el IVA superreducido como criterio: deja fuera la carne y el pescado, y su lista cambia por ley.

## Después de la v1

| Idea | Valor | Por qué espera |
|---|---|---|
| Índice de precios personal, comparado con el IPC de alimentos del INE | La función más llamativa para el portfolio | Hecho en la fase 7: ver [08-precios.md](08-precios.md) |
| Demo pública estática | Probar sin instalar nada | Preparada en la fase 9: ver [10-demo-publica.md](10-demo-publica.md) |
| Catálogo de Mercadona | Precio actual y formato de cada producto | Hecho en la fase 8: ver [09-catalogo.md](09-catalogo.md) |
| Consum y comparador entre cadenas | Dónde sale mejor cada producto | Faltan tickets de Consum y una tabla de equivalencias |
| Descarga de tickets desde Gmail | Reunir todos los PDF de golpe | Pide permiso para leer todo el correo; iría fuera de la app |
| Hábitos: día, hora y frecuencia de reposición | Curioso y barato de hacer | No es esencial |
| Presupuesto mensual por categoría | Uso recurrente | No es esencial |
| Más supermercados | Extensión por la comunidad | Primero hay que estabilizar la interfaz de los parsers |
| Lectura de tickets escaneados (OCR) | Aprovechar tickets en papel | Es más propensa a errores y necesita su propia validación |
| Funciones con IA | Ver [03-arquitectura.md](03-arquitectura.md) | Fase propia |

## Fuera de alcance

Cuentas de usuario, despliegue en Internet (salvo la demo con datos inventados), aplicación móvil, consulta directa de precios en webs de supermercados y conexión con el correo desde la app.

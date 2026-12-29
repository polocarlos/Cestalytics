# Demo pública

Permite probar Cestalytics en Internet sin instalar nada, siempre con compras inventadas.

## Sin servidor

Es la misma web, compilada en modo demo. En lugar de llamar a la API, lee respuestas ya calculadas: unos 330 ficheros JSON, 4,6 MB en total. Cada pantalla descarga solo los suyos.

| | Aplicación local | Demo pública |
|---|---|---|
| Datos | Los tuyos, o la demo | Solo la demo |
| Respuestas | La API las calcula | Calculadas de antemano |
| Subir tickets | Sí | No |
| Corregir y borrar | Sí | No |
| Catálogo de Mercadona | Si se descarga | No aparece |

Así se cumple lo que exige el alcance: **no puede recibir tickets reales**, porque no hay nada que los reciba ni un botón para elegirlos. Además, no guarda datos de quien la visita, no necesita mantenimiento y se aloja gratis.

## Cómo se genera

`npm run build:demo`, desde `frontend/`:

1. Compila la web en modo demo.
2. Crea la demo con el generador de siempre y guarda todas las respuestas que pide la web (`backend/scripts/export_demo.py`).

La fecha de la demo y el número de compras al azar están en `frontend/src/publicDemo.json`, que leen las dos partes. La fecha es fija para que la demo sea siempre igual. Para actualizarla basta con cambiarla y volver a publicar.

En la web, `LocalOnly` oculta lo que necesita un servidor. Solo quedan los periodos fijos, porque las fechas libres no se pueden calcular de antemano.

## Publicación

El flujo «Publicar la demo» la compila, la comprueba y la sube a GitHub Pages. Solo se ejecuta a mano.

Antes de la primera vez hay que elegir «GitHub Actions» en Settings > Pages > Source. El resultado son ficheros estáticos, y cualquier otro alojamiento serviría.

## Pruebas

`npm run test:demo` recorre la demo compilada y comprueba que:

- todas las pantallas, periodos y tickets tienen sus datos;
- no se piden datos a otros servidores, salvo el fondo del mapa;
- no hay ningún campo para subir ficheros ni botones para cambiar datos;
- se mantienen el contraste y el ancho de un móvil.

# Instalación

Que alguien sin conocimientos técnicos pueda usar Cestalytics siguiendo una guía corta, sin clonar el repositorio ni compilar.

## Qué recibe el usuario

Un `.zip` en la página de versiones de GitHub, con:

- `compose.yml`, que indica qué imagen usar y dónde guardar los datos;
- tres accesos para Windows: abrir, cerrar y actualizar;
- un `LEEME.txt` con lo imprescindible.

La imagen está ya preparada en el registro de GitHub, para ordenadores Intel, AMD y Mac con chip de Apple. Docker sigue siendo necesario: evita instalar Python, Node y sus dependencias.

El mismo `compose.yml` sirve para quien desarrolla: con `--build` usa el código de la carpeta en lugar de la imagen publicada.

## Datos

El nombre del proyecto es fijo, así que los datos están siempre en el volumen `cestalytics_data`, aunque se cambie la carpeta de sitio. Actualizar no los toca.

## Copia de seguridad

Es la base de datos entera en un solo fichero. Al recuperarla:

1. Se comprueba, en una carpeta temporal, que es una base de datos de Cestalytics, que no está dañada y que no trae disparadores ni vistas.
2. Se actualiza a la versión actual, si es más antigua. Si es más nueva, se rechaza.
3. Solo entonces sustituye a los datos actuales, en un único paso.

Si algo falla, no cambia nada. La copia no está cifrada, y la pantalla lo avisa.

## Publicar una versión

Se sube una etiqueta con el número, por ejemplo `v1.0.0`. El flujo «Publicar una versión» comprueba que la imagen arranca, la publica y crea la página con el `.zip`. El número se ve en «Tus datos».

La primera vez hay que hacer pública la imagen, en la página del paquete en GitHub.

## Límites

- Los accesos de Windows no están firmados, y Windows puede avisar al abrirlos. Firmarlos exige un certificado de pago.
- Los accesos de Windows no llevan acentos: con ellos, Windows se salta letras al leerlos.
- Mac y Linux se manejan desde el terminal.

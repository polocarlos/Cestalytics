# Instalación

Que alguien sin conocimientos técnicos pueda usar Cestalytics siguiendo una guía corta, sin clonar el repositorio ni compilar.

## Dos formas de instalarla

| | Programa de Windows | Docker |
|---|---|---|
| Para quién | La opción principal en Windows | Mac, Linux y quien ya use Docker |
| Descarga | `Cestalytics-Windows.zip` | `Cestalytics-Docker.zip` |
| Qué hay que instalar antes | Nada | Docker Desktop |
| Dirección | `127.0.0.1:8421` | `localhost:8080` |
| Datos | `%LOCALAPPDATA%\Cestalytics` | Volumen `cestalytics_data` |

La aplicación es la misma. Los puertos son distintos para poder tener las dos a la vez y pasar los datos con una copia de seguridad. En ambos casos los datos están fuera de la carpeta descargada, así que actualizar no los toca.

## Programa de Windows

PyInstaller reúne en una carpeta Python, la API y la web compilada. El código propio está en `backend/app/desktop.py`:

- Arranca el servidor y abre el navegador.
- Muestra una ventana pequeña. Al cerrarla, Cestalytics se detiene.
- No se abre dos veces: la segunda solo vuelve a abrir el navegador.
- Guarda los errores en un fichero, porque no hay consola.

GitHub lo crea en cada cambio y lo prueba: abre el programa, importa los tickets de ejemplo, guarda y recupera una copia, lo cierra y comprueba que los datos siguen ahí.

## Docker

El `.zip` contiene `compose.yml`, tres accesos para Windows y un `LEEME.txt`. La imagen está ya preparada en el registro de GitHub, para ordenadores Intel, AMD y Mac con chip de Apple.

El mismo `compose.yml` sirve para quien desarrolla: con `--build` usa el código de la carpeta en lugar de la imagen publicada. El nombre del proyecto es fijo, para que los datos estén siempre en el mismo volumen.

## Copia de seguridad

Es la base de datos entera en un solo fichero. Al recuperarla:

1. Se comprueba, en una carpeta temporal, que es una base de datos de Cestalytics, que no está dañada y que no trae disparadores ni vistas.
2. Se actualiza a la versión actual, si es más antigua. Si es más nueva, se rechaza.
3. Solo entonces sustituye a los datos actuales, en un único paso.

Si algo falla, no cambia nada. La copia no está cifrada, y la pantalla lo avisa.

## Publicar una versión

Se sube una etiqueta con el número, por ejemplo `v1.0.0`. El flujo «Publicar una versión» crea y prueba el programa de Windows y la imagen, y solo si ambos funcionan publica la página con los dos `.zip`. El número se ve en «Tus datos».

La primera vez hay que hacer pública la imagen, en la página del paquete en GitHub.

## Límites

- El programa y los accesos de Windows no están firmados. Windows puede avisar al abrirlos, y algún antivirus, desconfiar. Firmarlos exige un certificado de pago.
- Los accesos de Windows para Docker no llevan acentos: con ellos, Windows se salta letras al leerlos.
- Mac y Linux se manejan desde el terminal.
- No hay actualización automática: se descarga la versión nueva.

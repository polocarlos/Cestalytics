# Instalar Cestalytics

Se instala una vez y después se abre como cualquier otro programa. Tus datos se quedan en tu ordenador.

## 1. Instala Docker Desktop

Cestalytics funciona dentro de Docker, un programa gratuito para uso personal. Descárgalo de [su página](https://www.docker.com/products/docker-desktop/), instálalo y ábrelo una vez. En Windows puede pedirte que reinicies.

## 2. Descarga Cestalytics

En la página de [la última versión](https://github.com/polocarlos/Cestalytics/releases/latest), descarga `Cestalytics.zip` y descomprímelo donde quieras tenerlo, por ejemplo en Documentos.

## 3. Ábrela

**En Windows**, haz doble clic en **Abrir Cestalytics**. Si Docker está cerrado, lo abre. La primera vez descarga la aplicación, y puede tardar unos minutos.

Es posible que Windows avise de que no reconoce el programa, porque no está firmado. Pulsa «Más información» y «Ejecutar de todas formas». Es un fichero de texto: puedes ver lo que hace con el Bloc de notas.

**En Mac y Linux**, abre un terminal en la carpeta y escribe:

```bash
docker compose up --detach --no-build --wait
```

Cestalytics estará en <http://localhost:8080>. Pulsa **Subir tickets** y elige tus PDF, o prueba antes con los datos de ejemplo.

![Resumen de Cestalytics](capturas/resumen.png)

## En el día a día

| | Windows | Mac y Linux |
|---|---|---|
| Abrir | «Abrir Cestalytics» | `docker compose up --detach --no-build --wait` |
| Cerrar | «Cerrar Cestalytics» | `docker compose stop` |
| Actualizar | «Actualizar Cestalytics» | `docker compose pull` y volver a abrirla |

Si no la cierras, volverá a arrancar con Docker. Actualizar conserva tus datos, pero es buena idea guardar antes una copia.

## Copia de seguridad

Al pie de cualquier pantalla está **Tus datos y copia de seguridad**.

![Pantalla de copia de seguridad](capturas/tus-datos.png)

- **Guardar una copia** descarga un fichero con tus tickets, tus correcciones y la posición de tus tiendas. No está cifrado: guárdalo donde solo tú puedas abrirlo.
- **Recuperar una copia** sustituye todo lo que haya por el contenido del fichero. Si está dañado o no es de Cestalytics, no cambia nada.

Sirve también para cambiar de ordenador: guarda la copia en el antiguo, instala Cestalytics en el nuevo y recupérala.

## Desinstalar

1. Guarda una copia si quieres conservar tus datos.
2. En un terminal, dentro de la carpeta, escribe `docker compose down --volumes --rmi all`. **Borra la aplicación y todos tus datos.**
3. Borra la carpeta y, si no lo usas para nada más, desinstala Docker Desktop.

## Problemas frecuentes

**«No se encuentra Docker».** Docker Desktop no está instalado. Si lo acabas de instalar, reinicia el ordenador.

**«Docker no ha respondido».** Abre Docker Desktop y espera a que indique que está en marcha. En Windows, si avisa de que falta WSL o la virtualización, sigue sus instrucciones.

**«port is already allocated».** Otro programa usa el puerto 8080. Abre `compose.yml` con un editor de texto y cambia `127.0.0.1:8080` por `127.0.0.1:8090`. La dirección pasará a ser <http://localhost:8090>, y en Windows tendrás que abrirla a mano.

**La página no carga.** Comprueba en Docker Desktop que `cestalytics` está en marcha. Para ver qué ocurre, escribe `docker compose logs` en la carpeta.

**Un ticket no se reconoce.** Tiene que ser el PDF digital de Mercadona o de Consum, no una foto ni un escaneado. Si lo es y sigue fallando, [cuéntalo aquí](https://github.com/polocarlos/Cestalytics/issues), **sin adjuntar el ticket**: contiene datos personales.

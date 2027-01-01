# Instalar Cestalytics

Se prepara una vez y después se abre como cualquier otro programa. Tus datos se quedan en tu ordenador.

- [Windows](#windows)
- [Mac y Linux](#mac-y-linux), con Docker

## Windows

1. En la página de [la última versión](https://github.com/polocarlos/Cestalytics/releases/latest), descarga `Cestalytics-Windows.zip`.
2. Haz clic derecho en el fichero, elige **Extraer todo** y guarda la carpeta donde quieras tenerla, por ejemplo en Documentos.
3. Abre la carpeta y haz doble clic en **Cestalytics**.

Es posible que Windows avise de que no reconoce el programa, porque no está firmado: la firma exige un certificado de pago. Pulsa «Más información» y «Ejecutar de todas formas».

Se abrirá en su propia ventana. Pulsa **Subir tickets** y elige tus PDF, o prueba antes con los datos de ejemplo.

![Resumen de Cestalytics](capturas/resumen.png)

**Para cerrarla**, cierra la ventana. Si se están importando tickets, te preguntará antes.

**Para tenerla a mano**, haz clic derecho en el programa y crea un acceso directo. No saques el programa de su carpeta: necesita lo que hay en ella.

**Para actualizarla**, cierra Cestalytics, descarga la versión nueva y sustituye la carpeta. En la versión 1.0.0, se cierra desde su ventana pequeña, no desde el navegador. Tus datos están en otro sitio y se conservan, pero es buena idea guardar antes una copia.

**Para desinstalarla**, borra la carpeta. Tus datos seguirán en `%LOCALAPPDATA%\Cestalytics`: escríbelo en la barra de direcciones del Explorador de archivos y borra también esa carpeta si no los quieres.

## Mac y Linux

Cestalytics funciona dentro de Docker, un programa gratuito para uso personal.

1. Instala [Docker Desktop](https://www.docker.com/products/docker-desktop/) y ábrelo una vez.
2. En la página de [la última versión](https://github.com/polocarlos/Cestalytics/releases/latest), descarga `Cestalytics-Docker.zip` y descomprímelo.
3. Abre un terminal en esa carpeta y escribe:

```bash
docker compose up --detach --no-build --wait
```

Cestalytics estará en <http://localhost:8080>. La primera vez tarda más, porque se descarga.

| | Mac y Linux | Windows con Docker |
|---|---|---|
| Abrir | `docker compose up --detach --no-build --wait` | «Abrir Cestalytics» |
| Cerrar | `docker compose stop` | «Cerrar Cestalytics» |
| Actualizar | `docker compose pull` y volver a abrirla | «Actualizar Cestalytics» |

Si no la cierras, volverá a arrancar con Docker. Actualizar conserva tus datos.

**Para desinstalarla**, escribe `docker compose down --volumes --rmi all` en la carpeta. **Borra la aplicación y todos tus datos.**

## Copia de seguridad

Al pie de cualquier pantalla está **Tus datos y copia de seguridad**.

![Pantalla de copia de seguridad](capturas/tus-datos.png)

- **Guardar una copia** descarga un fichero con tus tickets, tus correcciones y la posición de tus tiendas. No está cifrado: guárdalo donde solo tú puedas abrirlo.
- **Recuperar una copia** sustituye todo lo que haya por el contenido del fichero. Si está dañado o no es de Cestalytics, no cambia nada.

Sirve también para cambiar de ordenador, o para **pasar de Docker al programa de Windows**: guarda la copia en la instalación antigua y recupérala en la nueva.

## Problemas frecuentes

**Un ticket no se reconoce.** Tiene que ser el PDF digital de Mercadona o de Consum, no una foto ni un escaneado. Si lo es y sigue fallando, [cuéntalo aquí](https://github.com/polocarlos/Cestalytics/issues), **sin adjuntar el ticket**: contiene datos personales.

### Programa de Windows

**El antivirus lo bloquea.** Puede desconfiar de los programas nuevos sin firmar. Comprueba que lo has descargado de la página de versiones de este repositorio. Si prefieres no permitirlo, usa la instalación con Docker.

**Se abre en el navegador.** A tu Windows le falta WebView2, que normalmente viene instalado. Puedes usar Cestalytics así: deja abierta la ventana pequeña mientras la uses y ciérrala para detenerla. Si prefieres la ventana propia, instala [WebView2](https://developer.microsoft.com/microsoft-edge/webview2/), de Microsoft, y vuelve a abrirla.

**La ventana se queda en blanco.** Abre Cestalytics en el navegador: en la carpeta del programa, escribe `cmd` en la barra de direcciones del Explorador de archivos y pulsa Intro. En la ventana negra que aparece, escribe `Cestalytics.exe --navegador`.

**«Hay abierta una versión anterior».** Cierra la ventana pequeña de la versión 1.0.0 y vuelve a abrir la nueva.

**«Otro programa está usando el puerto 8421».** Reinicia el ordenador. Si continúa, usa la instalación con Docker.

**«Ha ocurrido un error».** El motivo queda en `%LOCALAPPDATA%\Cestalytics\errores.log`.

### Docker

**«No se encuentra Docker».** Docker Desktop no está instalado. Si lo acabas de instalar, reinicia el ordenador.

**«Docker no ha respondido».** Abre Docker Desktop y espera a que indique que está en marcha. En Windows, si avisa de que falta WSL o la virtualización, sigue sus instrucciones.

**«port is already allocated».** Otro programa usa el puerto 8080. Abre `compose.yml` con un editor de texto y cambia `127.0.0.1:8080` por `127.0.0.1:8090`. La dirección pasará a ser <http://localhost:8090>, y en Windows tendrás que abrirla a mano.

**La página no carga.** Comprueba en Docker Desktop que `cestalytics` está en marcha. Para ver qué ocurre, escribe `docker compose logs` en la carpeta.

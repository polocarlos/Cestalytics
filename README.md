# Cestalytics

Aplicación local para analizar tickets de Mercadona en PDF: en qué se va el dinero y cómo cambian los precios. Tus datos se quedan en tu ordenador.

> **En desarrollo.** Ya se pueden subir tickets y ver los análisis. Faltan el mapa de tiendas y la demo con datos inventados. El plan y las decisiones están en [contrato/](contrato/README.md).

## Qué hace

- **Resumen:** gasto por mes y productos que más suben y bajan de precio.
- **Productos:** evolución del precio de cada uno. En las bandejas de peso variable estima el importe habitual.
- **Cesta:** gasto por categoría, porcentaje de primera necesidad e IVA pagado.
- **Tickets:** detalle de cada compra. Los repetidos no cuentan dos veces.

Los PDF no se guardan, y los datos de la tarjeta se descartan al leerlos. Puedes corregir las categorías, exportarlo todo a CSV o borrarlo cuando quieras.

## Arrancar

Solo necesitas [Docker](https://docs.docker.com/get-started/get-docker/).

```bash
docker compose up --build
```

Abre <http://localhost:8080>. Para pararla, pulsa `Ctrl+C`. Los datos se conservan en un volumen de Docker entre una sesión y otra.

## Desarrollo

Para trabajar en el código con recarga automática, consulta [docs/desarrollo.md](docs/desarrollo.md).

## Licencia

[MIT](LICENSE). Proyecto independiente, sin relación con Mercadona.

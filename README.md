# Cestalytics

Aplicación local para analizar tickets de Mercadona en PDF: en qué se va el dinero y cómo cambian los precios. Tus datos se quedan en tu ordenador.

> **En desarrollo.** Ya se pueden importar tickets, pero solo desde la documentación interactiva de la API (<http://localhost:8080/api/docs>). La pantalla de subida y los análisis llegarán en las próximas fases. El plan y las decisiones están en [contrato/](contrato/README.md).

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

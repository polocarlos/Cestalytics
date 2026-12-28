# Desarrollo

Necesitas [uv](https://docs.astral.sh/uv/) y Node.js 26. uv descarga la versión de Python si hace falta.

## Arrancar con recarga automática

En una terminal, la API:

```bash
cd backend
uv run uvicorn app.main:app --reload
```

En otra, la web:

```bash
cd frontend
npm install
npm run dev
```

Abre <http://localhost:5173>. Vite reenvía a la API las peticiones que empiezan por `/api`. La documentación interactiva de la API está en <http://localhost:8000/api/docs>.

## Comprobaciones

Son las mismas que ejecuta la integración continua.

| Carpeta | Órdenes |
|---|---|
| `backend/` | `uv run ruff check .`, `uv run ruff format --check .`, `uv run mypy`, `uv run pytest` |
| `frontend/` | `npm run lint`, `npm run format:check`, `npm run test`, `npm run build` |

## Organización

- `backend/app/api/`: rutas HTTP, sin lógica de negocio.
- `backend/tests/`: tests de la API.
- `frontend/src/api/`: llamadas a la API.
- `frontend/src/styles/`: colores, tipografía y estilos generales.

## Datos personales

`tickets/`, las bases de datos, `.env` y `config/secrets/` están excluidos de Git. No uses tickets reales en tests ni en capturas.

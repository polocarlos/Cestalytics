# Etapa 1: Node compila la web. Esta etapa no forma parte de la imagen final.
FROM node:26-slim AS web
WORKDIR /build
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Etapa 2: Python ejecuta la API y sirve la web compilada.
FROM python:3.15-slim
WORKDIR /srv
RUN pip install --no-cache-dir --root-user-action=ignore uv==0.14.0
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --locked --no-dev --no-cache
COPY backend/app ./app
COPY --from=web /build/dist ./static

# /data guarda la base de datos. Se crea aquí para que el usuario sin
# privilegios pueda escribir en el volumen.
RUN useradd --create-home cestalytics && mkdir /data && chown cestalytics /data
USER cestalytics

ENV PATH="/srv/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    CESTALYTICS_DATABASE_PATH=/data/cestalytics.db \
    CESTALYTICS_STATIC_DIR=/srv/static
# El número se indica al publicar una versión.
ARG VERSION=""
ENV CESTALYTICS_VERSION=$VERSION
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://localhost:8000/api/health', timeout=2)"]
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

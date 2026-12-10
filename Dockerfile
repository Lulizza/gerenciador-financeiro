# Imagem única do Fluxo: as telas compiladas + a API que as serve.
# Construída pelo deploy/compose.yml (contexto: raiz do repositório).

# --- 1. Telas (React/Vite) ---
FROM node:24-alpine AS telas
WORKDIR /telas
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

# --- 2. API (FastAPI) ---
FROM python:3.12-slim AS app
ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PROJECT_ENVIRONMENT=/app/.venv
RUN pip install --no-cache-dir uv
WORKDIR /app

# Dependências primeiro: a camada só é refeita quando o uv.lock muda.
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project
COPY backend/ ./
COPY --from=telas /telas/dist /app/telas

# Sem root. O banco e os backups ficam no volume /dados.
RUN useradd --system --uid 10001 --home-dir /app fluxo \
    && mkdir -p /dados \
    && chown fluxo /dados
USER fluxo

ENV PATH=/app/.venv/bin:$PATH \
    FLUXO_AMBIENTE=prod \
    FLUXO_DATABASE_URL=sqlite:////dados/fluxo.db \
    FLUXO_PASTA_TELAS=/app/telas
EXPOSE 8000

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s \
    CMD python -c "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/api/saude', timeout=3)"

# Migrations antes de subir. --proxy-headers: o IP real vem do Caddy (o limite de
# tentativas de login é por IP). A porta 8000 só é alcançável pela rede interna.
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn --factory app.main:create_app --host 0.0.0.0 --port 8000 --proxy-headers --forwarded-allow-ips='*' --no-access-log"]

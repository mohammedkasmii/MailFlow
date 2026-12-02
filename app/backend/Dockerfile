# MailFlow backend image (api, worker and init share it). Build context: repository root.
FROM python:3.12-slim

ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    UV_LINK_MODE=copy UV_COMPILE_BYTECODE=1 UV_PROJECT_ENVIRONMENT=/opt/venv \
    PATH=/opt/venv/bin:$PATH
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /usr/local/bin/uv

# The reused V1 contract package (path dependency), then the backend dependencies (cached layer)
COPY benchmarks/pyproject.toml /src/benchmarks/pyproject.toml
COPY benchmarks/src /src/benchmarks/src
WORKDIR /src/app/backend
COPY app/backend/pyproject.toml app/backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-install-project

COPY app/backend/ ./
RUN uv sync --frozen --no-dev
COPY knowledge-base/taxonomy.json knowledge-base/priority_rules.json /src/knowledge-base/
COPY app/fixtures /src/app/fixtures

RUN useradd --system --uid 10001 mailflow
USER mailflow
EXPOSE 8000
CMD ["uvicorn", "mailflow_app.api:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]

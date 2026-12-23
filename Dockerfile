FROM ghcr.io/astral-sh/uv:0.12.1 AS uv
FROM python:3.12-slim-bookworm

COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never \
    PATH="/srv/xr-drpg/.venv/bin:$PATH"

WORKDIR /srv/xr-drpg
COPY pyproject.toml uv.lock README.md ./
RUN uv sync --locked --no-default-groups --no-install-project --no-cache
COPY app ./app
COPY ml ./ml
COPY scripts ./scripts
COPY alembic.ini ./
COPY migrations ./migrations
RUN uv sync --locked --no-default-groups --no-editable --no-cache \
    && groupadd --system --gid 10001 xrdrpg \
    && useradd --system --uid 10001 --gid xrdrpg --no-create-home --shell /usr/sbin/nologin xrdrpg

USER 10001:10001
EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]

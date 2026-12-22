FROM ghcr.io/astral-sh/uv:0.13.7@sha256:96f40d3904aad8d0bd010539001d36c8e2188b981e1334471a90c4a1d93bb490 AS uv

FROM python:3.13-slim-trixie@sha256:608ead88b4be5e5f73e861b3fc7cc07076c9565a907051140a252e4d7be36534
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 PATH=/app/.venv/bin:$PATH
# Server threads share one memory pool, so freed photo memory is used again.
ENV MALLOC_ARENA_MAX=1
WORKDIR /app

COPY --from=uv /uv /usr/local/bin/uv
COPY pyproject.toml uv.lock ./
RUN uv sync --locked --no-dev --no-cache --no-python-downloads \
    && rm /usr/local/bin/uv

COPY manage.py start.sh ./
COPY config config
COPY accounts accounts
COPY lessons lessons
COPY templates templates

RUN useradd --uid 10001 --no-create-home reader \
    && install -d -o reader -g reader /data
USER reader
VOLUME /data
EXPOSE 8000
CMD ["./start.sh"]

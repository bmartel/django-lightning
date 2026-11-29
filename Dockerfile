# syntax=docker/dockerfile:1.7
# Multi-stage Dockerfile for django-lightning powered by django-bolt and uv

# ==============================================================================
# Stage 1: Builder (dependency resolution + optional Rust native extension)
# ==============================================================================
FROM python:3.15.1-slim-trixie@sha256:533b0b2f9b5d46fd097091cf826f27902f1d6c3bca714b6dc74551356aa97a51 AS builder

COPY --from=ghcr.io/astral-sh/uv:0.13.9@sha256:d3b601f0c7b118bc1753febf7c41cc80981df678445e0254284eecf84db79a7d /uv /uvx /bin/

# >>> rust
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY --from=rust:1.97-slim-bookworm@sha256:2775a09d208ff0d7c1f50490c45b62db929e87ba1dcbc3f2132ac71a704bcdd3 /usr/local/cargo /usr/local/cargo
COPY --from=rust:1.97-slim-bookworm@sha256:2775a09d208ff0d7c1f50490c45b62db929e87ba1dcbc3f2132ac71a704bcdd3 /usr/local/rustup /usr/local/rustup

ENV RUSTUP_HOME=/usr/local/rustup \
    CARGO_HOME=/usr/local/cargo \
    PATH="/usr/local/cargo/bin:$PATH"
# <<< rust

WORKDIR /app

ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy

COPY pyproject.toml uv.lock README.md ./
COPY django_lightning/ ./django_lightning/
# >>> rust
COPY rust_core/ ./rust_core/
# <<< rust

# Install production runtime dependencies and non-editable django_lightning
# (including the compiled _native extension) strictly from uv.lock.
RUN --mount=type=cache,target=/root/.cache/uv \
    # >>> rust
    --mount=type=cache,target=/usr/local/cargo/registry \
    --mount=type=cache,target=/app/rust_core/target \
    # <<< rust
    uv sync --frozen --no-dev --extra starter --no-editable

# >>> rust
# Put the compiled extension next to the package sources, so the copy of
# django_lightning that the runtime stage takes from here is complete.
# The path is globbed so a base-image Python upgrade does not break the build.
RUN cp .venv/lib/python3.*/site-packages/django_lightning/_native*.so django_lightning/
# <<< rust

# ==============================================================================
# Stage 2: Development (target: dev)
# Includes dev dependencies (pytest, ruff, mypy, maturin) and uv for hot-reload.
# ==============================================================================
FROM builder AS dev

COPY app/ ./app/
COPY config/ ./config/
COPY manage.py ./

RUN --mount=type=cache,target=/root/.cache/uv \
    uv sync --frozen

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    DJANGO_SETTINGS_MODULE=config.settings

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=2).read()"]

CMD ["uv", "run", "--no-sync", "manage.py", "runbolt", "--host", "0.0.0.0", "--port", "8000", "--dev"]

# ==============================================================================
# Stage 3: Production Runtime (target: runner)
# Minimal, read-only-capable non-root image without uv, build tools, tests or the
# Rust workspace sources.
# ==============================================================================
FROM python:3.15.1-slim-trixie@sha256:533b0b2f9b5d46fd097091cf826f27902f1d6c3bca714b6dc74551356aa97a51 AS runner

ARG APP_VERSION=dev
ARG VCS_REF=unknown
ARG BUILD_DATE=unknown

LABEL org.opencontainers.image.title="django-lightning" \
      org.opencontainers.image.description="High-performance Django starter powered by django-bolt" \
      # >>> template-only
      org.opencontainers.image.source="https://github.com/bmartel/django-lightning" \
      # <<< template-only
      org.opencontainers.image.licenses="MIT" \
      org.opencontainers.image.version="${APP_VERSION}" \
      org.opencontainers.image.revision="${VCS_REF}" \
      org.opencontainers.image.created="${BUILD_DATE}"

# A fixed numeric UID/GID lets orchestrators verify the container is non-root.
# The package installer is removed: nothing is installed at runtime, and leaving
# it in place only adds attack surface (and vulnerability-scanner findings).
# hadolint ignore=DL3005
RUN apt-get update && \
    # Base image tags lag behind Debian security updates; apply the pending ones.
    apt-get upgrade -y --no-install-recommends && \
    rm -rf /var/lib/apt/lists/* && \
    groupadd --gid 10001 --system app && \
    useradd --uid 10001 --gid 10001 --system --no-create-home --shell /usr/sbin/nologin app && \
    python -m pip uninstall --yes --quiet pip && \
    rm -rf /root/.cache

WORKDIR /app

# Copy only what runs: the virtualenv, the django_lightning package as prepared by
# the builder (with its compiled extension when the project has one), and the
# application. Sources of the Rust workspace, tests, scripts and tooling stay out.
# django_lightning is taken from the builder rather than from the build context so
# that a package without its extension can never shadow the complete one.
COPY --from=builder /app/.venv /app/.venv
COPY --from=builder /app/django_lightning ./django_lightning
COPY app/ ./app/
COPY config/ ./config/
COPY manage.py ./

# Collect static assets at build time so the runtime container can mount /
# read-only (only /tmp needs to be writable). Use a single-use random key so
# production startup validation passes without baking a static secret.
RUN SECRET_KEY="$(/app/.venv/bin/python -c 'import secrets; print(secrets.token_urlsafe(48))')" \
    DATABASE_URL="sqlite:////tmp/build.sqlite3" \
    ALLOWED_HOSTS="localhost" \
    DJANGO_SETTINGS_MODULE="config.settings" \
    /app/.venv/bin/python manage.py collectstatic --noinput && \
    rm -f /tmp/build.sqlite3*

USER 10001:10001

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONOPTIMIZE=1 \
    DJANGO_SETTINGS_MODULE=config.settings \
    WEB_CONCURRENCY=4

EXPOSE 8000

HEALTHCHECK --interval=10s --timeout=3s --start-period=10s --retries=3 \
    CMD ["python", "-c", "import urllib.request; urllib.request.urlopen('http://127.0.0.1:8000/health/live', timeout=2).read()"]

# Use exec so python/runbolt receives SIGTERM directly as PID 1.
CMD ["sh", "-c", "exec python manage.py runbolt --host 0.0.0.0 --port 8000 --processes \"${WEB_CONCURRENCY:-4}\""]

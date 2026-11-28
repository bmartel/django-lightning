---
name: django-bolt-docker
description: Building hardened multi-stage Docker images (UID 10001, read-only rootfs, uv sync) and local/production docker-compose environments with Caddy 2, PostgreSQL, and Redis.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: devops
  tags: [docker, docker-compose, containerization, django-bolt, uv, caddy, letsencrypt, ssl]
---

# Django-Bolt Docker & Containerization

## Container Architecture (`Dockerfile`)

The project's multi-stage `Dockerfile` defines three targets:

1. **`builder`**: Uses a digest-pinned `python:3.13-slim-trixie` image, copies `uv` and a pinned Rust toolchain, and runs `uv sync --frozen --no-dev --extra starter --no-editable` to install production dependencies and compile the `django_lightning._native` extension into `/app/.venv`. It then copies the compiled extension next to the package sources in `/app/django_lightning` so the runtime stage can take one complete package.
2. **`dev`** (`target: dev`): Copies `app/`, `config/`, and `manage.py`, runs `uv sync --frozen` (including `pytest`, `ruff`, `mypy`, `maturin`), and runs `uv run --no-sync manage.py runbolt --host 0.0.0.0 --port 8000 --dev`.
3. **`runner`** (`target: runner`): Hardened production image on the same pinned Python base:
   - Applies pending Debian security updates, creates fixed numeric UID/GID `10001:10001` (`app`), removes `pip`, and omits `uv` and build toolchains.
   - Copies only `/app/.venv`, `django_lightning/` **from the builder stage** (never from the build context, so a package without its compiled extension cannot shadow the complete one), `app/`, `config/`, and `manage.py`. `rust_core/`, `cli/`, `tests/`, and `scripts/` stay out of the image.
   - Runs `collectstatic --noinput` during image build with an ephemeral `SECRET_KEY` and `/tmp/build.sqlite3` so the runtime container can mount `/` read-only (only `/tmp` needs to be writable).
   - Runs as `USER 10001:10001` with `PYTHONOPTIMIZE=1` and `WEB_CONCURRENCY=4`.
   - Health check probes `http://127.0.0.1:8000/health/live` via `urllib.request`.
   - Entrypoint executes `runbolt` directly via `exec` as PID 1:
     `CMD ["sh", "-c", "exec python manage.py runbolt --host 0.0.0.0 --port 8000 --processes \"${WEB_CONCURRENCY:-4}\""]`

Never run `uvicorn`, `gunicorn`, `daphne`, or `hypercorn` in any stage.

## Local Development Stack (`docker-compose.yml`)

`docker-compose.yml` uses `target: dev` and starts:
- `migrate`: runs `uv run --no-sync manage.py migrate --noinput` after `db` is healthy.
- `web`: runs `uv run --no-sync manage.py runbolt --host 0.0.0.0 --port 8000 --dev` bound to `127.0.0.1:8000:8000`.
- `worker`: runs `uv run --no-sync saq app.tasks.settings`.
- `db`: `postgres:18.7-alpine` with volume mounted at `/var/lib/postgresql` (Postgres 18 layout).
- `redis`: `redis:8.12.0-alpine`.
- `caddy`: `caddy:2.11.9-alpine` on `127.0.0.1:80:80` using `Caddyfile` (`flush_interval -1` for SSE/WebSockets).

```bash
just docker-dev      # docker compose up --build
just docker-down     # docker compose down -v
just docker-build    # docker build --target runner -t django-lightning:latest .
```

## Production Stack (`docker-compose.prod.yml`)

`docker-compose.prod.yml` uses `target: runner` and `Caddyfile.prod` (automatic Let's Encrypt / ZeroSSL TLS on ports `80`, `443`, and `443/udp` with `caddy_data` and `caddy_config` volumes):

- **Hardened Containers**: `migrate`, `web`, `worker`, `caddy`, `db`, and `redis` run with `no-new-privileges:true`, `cap_drop: [ALL]` (adding only required capabilities where needed), `read_only: true`, and `tmpfs` `/tmp` mounts.
- **Network Isolation**: `db`, `redis`, `migrate`, and `worker` are attached only to the `backend` network (`internal: true`); `caddy` bridges `edge` to `web`.
- **Worker Command**: Because `uv` is absent in `runner`, `migrate` runs `python manage.py migrate --noinput` and `worker` runs `python -m saq app.tasks.settings`.
- **Required Variables**: `SECRET_KEY`, `DATABASE_URL`, `REDIS_URL`, `ALLOWED_HOSTS`, `POSTGRES_PASSWORD`, `DOMAIN`, and `LETSENCRYPT_EMAIL`.
- **Connection Budget**: Keep `WEB_CONCURRENCY * (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS) + worker_connections` below PostgreSQL's `max_connections`.

```bash
DOMAIN=api.example.com LETSENCRYPT_EMAIL=admin@example.com \
  SECRET_KEY=... DATABASE_URL=... REDIS_URL=... ALLOWED_HOSTS=api.example.com \
  POSTGRES_PASSWORD=... docker compose -f docker-compose.prod.yml up --build -d
```

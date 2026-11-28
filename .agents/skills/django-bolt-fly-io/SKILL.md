---
name: django-bolt-fly-io
description: Fly.io deployment, fly.toml setup, Fly Postgres database bindings, environment secrets management, and release commands using the hardened runner image.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: deployment
  tags: [fly.io, deployment, fly.toml, postgres, secrets, django-bolt]
---

# Django-Bolt Fly.io Deployment

## `fly.toml` Configuration

`fly.toml` builds the production `runner` stage of `Dockerfile`. Because `uv` is not installed in the `runner` image, `release_command` and remote console commands invoke `python manage.py` directly using the container's `/app/.venv/bin` `PATH`:

```toml
app = "django-lightning"
primary_region = "iad"

[build]
  dockerfile = "Dockerfile"

[deploy]
  release_command = "python manage.py migrate --noinput"

[env]
  DJANGO_SETTINGS_MODULE = "config.settings"
  ALLOWED_HOSTS = ".fly.dev"
  DEBUG = "0"
  WEB_CONCURRENCY = "2"
  DB_POOL_MAX_SIZE = "8"
  NATIVE_DB_MAX_CONNECTIONS = "8"
  TRUST_PROXY_HEADERS = "1"
  LOG_FORMAT = "json"

[http_service]
  internal_port = 8000
  force_https = true
  auto_stop_machines = "stop"
  auto_start_machines = true
  min_machines_running = 1
  processes = ["app"]

  [[http_service.checks]]
    grace_period = "10s"
    interval = "15s"
    method = "GET"
    path = "/health/ready"
    timeout = "2s"

[checks]
  [checks.live]
    type = "http"
    port = 8000
    method = "GET"
    path = "/health/live"
    interval = "15s"
    timeout = "2s"
    grace_period = "10s"
```

Keep `WEB_CONCURRENCY * (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS)` within your Fly Postgres `max_connections` limit.

## Deployment Commands

With `DEBUG = "0"`, `EnvSettings` requires `SECRET_KEY` (>= 32 chars, non-placeholder), `DATABASE_URL`, and explicit `ALLOWED_HOSTS` before the app will boot:

```bash
# Attach Fly Postgres (sets DATABASE_URL)
fly postgres attach --app django-lightning my-postgres-db

# Set required secrets
fly secrets set \
  SECRET_KEY="$(python3 -c 'import secrets; print(secrets.token_urlsafe(64))')" \
  REDIS_URL="redis://..." \
  USE_REDIS_CACHE="1"

# Deploy (runs release_command before swapping machines)
fly deploy
# or: just deploy-fly

# Enqueue a post-rollout async data migration (note: python, not uv, inside runner image)
fly ssh console -C "python manage.py async_migrate --enqueue <migration_name>"
```

Manual CI deployment is defined in `.github/workflows/deploy-fly.yml` (`workflow_dispatch`, requires `FLY_API_TOKEN` secret).

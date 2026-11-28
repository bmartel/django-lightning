---
name: django-bolt-background-workers
description: Async background tasks, SAQ worker configuration via django_lightning.worker.worker_settings, keyset fan-out for large datasets, and PgBouncer safety powered by SAQ and Redis.
---

# Async Background Tasks (`SAQ` + Redis)

`django-lightning` uses **SAQ (Simple Async Queue)** over Redis for background jobs and scheduled cron tasks. Tasks are native `async def` coroutines that call Django 6.x's async ORM directly inside the worker's asyncio event loop.

## Worker Configuration (`app/tasks.py` & `django_lightning.worker`)

SAQ runs outside Django's HTTP request lifecycle, so two hooks are required:
1. `django_lightning.worker.setup_django(settings_module)` initializes Django before models are imported.
2. `django_lightning.worker.close_stale_connections` runs as `before_process` and `after_process` around every job so idle/dropped database connections are recycled.

`django_lightning.worker.worker_settings(...)` wires both hooks and automatically registers the async data migration runner (`run_async_migration_task`) and scheduler (`process_pending_async_migrations`):

```python
# app/tasks.py
from saq import CronJob, Queue

from django_lightning.worker import setup_django, worker_settings

setup_django("config.settings")

from django.conf import settings as django_settings  # noqa: E402

queue = Queue.from_url(django_settings.REDIS_URL, name="lightning_jobs")


async def send_welcome_email(ctx, *, user_id: int):
    """Jobs get at-least-once delivery; keep handlers idempotent."""
    from app.models import User

    user = await User.objects.filter(id=user_id, is_active=True).only("id", "email").afirst()
    if not user:
        return {"status": "skipped", "message": f"User {user_id} not found or inactive"}
    return {"status": "success", "user_id": user.id, "email": user.email}


async def cleanup_expired_sessions(ctx):
    from django.contrib.sessions.models import Session
    from django.utils import timezone

    deleted, _ = await Session.objects.filter(expire_date__lt=timezone.now()).adelete()
    return {"status": "cleaned", "deleted": deleted}


MCP_ENQUEUEABLE_JOBS = ("send_welcome_email", "cleanup_expired_sessions")

settings = worker_settings(
    queue,
    functions=[send_welcome_email, cleanup_expired_sessions],
    cron_jobs=[CronJob(cleanup_expired_sessions, cron="17 * * * *", timeout=120, retries=3)],
    # Each running job that touches the ORM needs a DB connection; size within your DB pool.
    concurrency=django_settings.WORKER_CONCURRENCY,
)
```

Note the SAQ worker setting key is `"cron_jobs"` (handled by `worker_settings`). SAQ's default job timeout is 10 seconds; pass `timeout=...`, `retries=...`, and `retry_backoff=True` when enqueuing longer or external-I/O jobs.

## Processing Large Tables (Keyset & Fan-Out Patterns)

Never load a whole large table into memory inside a single job. Choose one of two patterns:

1. **Keyset Chunking (`akeyset_chunker`)**: Streams slices using `WHERE pk > last_seen ORDER BY pk LIMIT n`, keeping memory flat and avoiding server-side cursors:

```python
from app.models import User
from django_lightning.pagination import akeyset_chunker


async def process_active_users_job(ctx):
    processed = 0
    async for chunk in akeyset_chunker(
        User.objects.filter(is_active=True),
        chunk_size=2000,
        fields=("id", "email"),
    ):
        for row in chunk:
            _ = (row["id"], row["email"])
            processed += 1
    return {"processed": processed}
```

2. **Producer-Worker Fan-Out**: Split primary-key ranges across parallel jobs:

```python
from django.db import models

from app.models import User
from app.tasks import queue


async def fanout_user_jobs(ctx):
    bounds = await User.objects.aaggregate(min_id=models.Min("id"), max_id=models.Max("id"))
    min_id = bounds["min_id"] or 0
    max_id = bounds["max_id"] or 0
    if max_id == 0:
        return {"enqueued": 0}

    chunk_size = 10_000
    enqueued = 0
    for start_id in range(min_id, max_id + 1, chunk_size):
        end_id = start_id + chunk_size
        await queue.enqueue("process_id_range_batch", start_id=start_id, end_id=end_id)
        enqueued += 1
    return {"enqueued": enqueued}


async def process_id_range_batch(ctx, start_id: int, end_id: int):
    rows = [
        row
        async for row in User.objects.filter(
            id__gte=start_id, id__lt=end_id, is_active=True
        ).values("id", "email")
    ]
    return {"processed": len(rows)}
```

### PgBouncer Compatibility

Behind PgBouncer in transaction pooling mode (`DB_USE_PGBOUNCER=1` in `config/settings.py`), `DISABLE_SERVER_SIDE_CURSORS = True` is set automatically. Prefer `akeyset_chunker` or explicit bounded slices over unbounded `aiterator()`, or wrap `aiterator()` inside `async with transaction.aatomic():`.

## Enqueuing Tasks from API Handlers

Configure `LIGHTNING["WORKER_QUEUE"] = "app.tasks.queue"` in `config/settings.py` (used by `manage.py async_migrate --enqueue`), and enqueue jobs directly on `queue`:

```python
from django_bolt import BoltAPI

from app.tasks import queue

api = BoltAPI()


@api.post("/api/welcome/{user_id}")
async def enqueue_welcome(user_id: int):
    job = await queue.enqueue("send_welcome_email", user_id=user_id, retries=3, retry_backoff=True)
    return {"status": "enqueued" if job else "duplicate", "job_id": job.id if job else None}
```

## Running the Worker Process

- **Local development**: `just worker` (runs `uv run saq app.tasks.settings`) or `just dev-all` (runs `runbolt --dev` and SAQ worker together via `scripts/dev_launcher.py`).
- **Production containers / Kubernetes**: `python -m saq app.tasks.settings` (used in `docker-compose.prod.yml` and `k8s/deployment-worker.yaml`, where `uv` is not installed).

Keep `WORKER_CONCURRENCY * worker_replicas` within your database connection budget alongside web `WEB_CONCURRENCY * (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS)`.

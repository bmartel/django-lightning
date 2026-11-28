---
name: django-bolt-async-migrations
description: 2-Phase Zero-Downtime Async Background Data Migration Framework for django-lightning powered by django_lightning.async_migrations.BaseAsyncMigration and SAQ workers.
---

# 2-Phase Zero-Downtime Async Data Migration Framework

Running heavy data backfills inside synchronous `manage.py migrate` DDL commands can hold table locks, cause deployment timeouts, and block rolling updates. `django-lightning` separates schema changes from data backfills using `django_lightning.async_migrations` (`BaseAsyncMigration`, `register_async_migration`, `RunAsyncMigration`) and the tracking model `django_lightning.models.AsyncMigration` (table `django_lightning_asyncmigration`).

## The 2-Phase Migration Workflow

### Phase 1: Pre-Rollout Schema DDL

Run schema migrations before rolling out new application pods:

```bash
uv run manage.py makemigrations
uv run manage.py migrate
```

- Add nullable columns, new tables, or concurrent indexes (`AddIndexConcurrently` with `atomic = False` on PostgreSQL).
- Do not run large row-by-row backfills synchronously in Phase 1.

### Phase 2: Post-Rollout Async DML Backfill

Project-specific async migrations live in `<app>/async_migrations/` of any installed Django app and are auto-discovered by `discover_async_migrations()` (excluding `base`, `operations`, and `_`-prefixed modules):

```bash
# List registered async migrations and their status
uv run manage.py async_migrate --list

# Run a named migration in the current process and wait for completion
uv run manage.py async_migrate --run 0001_example_backfill

# Enqueue a named migration to the configured SAQ worker queue (LIGHTNING["WORKER_QUEUE"])
uv run manage.py async_migrate --enqueue 0001_example_backfill

# Run all incomplete migrations sequentially
uv run manage.py async_migrate --all
```

Pass `--batch-size N` to override a migration's `batch_size` for a single run.

## Creating a New Async Data Migration

Create a module inside `<app>/async_migrations/` (for example `app/async_migrations/m0002_backfill_user_avatars.py`), decorate the subclass with `@register_async_migration`, and implement `get_total_count(self)` and `process_batch(self, offset: int, limit: int) -> int`:

```python
from app.models import User
from django_lightning.async_migrations import BaseAsyncMigration, register_async_migration


@register_async_migration
class BackfillUserAvatarsMigration(BaseAsyncMigration):
    name = "0002_backfill_user_avatars"
    description = "Backfill default avatar URLs for user accounts without one."
    batch_size = 1000
    # Optional gates:
    # depends_on_django_migration = "app.0005_previous"
    # depends_on_async_migration = "0001_example_backfill"

    async def get_total_count(self) -> int:
        return await User.objects.filter(avatar_url="").acount()

    async def process_batch(self, offset: int, limit: int) -> int:
        # Select rows still needing work rather than paging with OFFSET;
        # processed rows drop out of the filter, making batches naturally resumable.
        user_ids = [
            pk
            async for pk in User.objects.filter(avatar_url="").values_list("id", flat=True)[:limit]
        ]
        if not user_ids:
            return 0

        updated = await User.objects.filter(id__in=user_ids, avatar_url="").aupdate(
            avatar_url="https://static.example.com/default-avatar.png"
        )
        # Return rows examined so the runner advances even if another write touched a row.
        return max(updated, len(user_ids))
```

Key runner guarantees (`django_lightning/async_migrations/base.py`):

- **Atomic Claiming**: `_claim` performs a compare-and-swap update on `AsyncMigration.status` so concurrent workers or cron runs never process the same migration at the same time.
- **Checkpointing, heartbeat and ownership**: Each completed batch updates `processed_count` and `heartbeat_at`; a keep-alive task also refreshes the heartbeat while a slow batch is still running. Every run holds a `claim_token`, and all progress writes are conditional on it. If a worker dies and the heartbeat is older than `stale_after_seconds` (default 900), another run takes the migration over from the checkpoint; if the original run turns out to be alive it sees that it lost ownership and stops without overwriting anything. Batches must be idempotent because a batch may be repeated after a crash.
- **Graceful Cancellation**: On `asyncio.CancelledError` (worker shutdown or timeout), the claim is released back to `STATUS_PENDING` while keeping `processed_count`.
- **Dependency Gating**: Unmet `depends_on_django_migration` or `depends_on_async_migration` dependencies park non-running migrations in `STATUS_DEFERRED`.

## Triggering from Standard Django Migrations

Use `RunAsyncMigration` (with `atomic = False`) inside a standard Django migration to register a migration as `STATUS_PENDING` for the worker scheduler:

```python
from django.db import migrations

from django_lightning.async_migrations import RunAsyncMigration


class Migration(migrations.Migration):
    atomic = False

    dependencies = [
        ("django_lightning", "0001_initial"),
    ]

    operations = [
        RunAsyncMigration("0002_backfill_user_avatars", sync=False),
    ]
```

- `sync=False` (default): inserts or leaves the `AsyncMigration` tracking row as `PENDING` for background workers.
- `sync=True`: executes the migration inline during `manage.py migrate`.

## Rolling Deploy Safety

When `django_lightning.worker.worker_settings(...)` is used with `async_migrations=True` (the default):

1. `process_pending_async_migrations` runs on the configured cron (`*/5 * * * *` by default) and skips any `PENDING`/`DEFERRED` migration name not yet registered in that worker's code.
2. Enqueued jobs run `run_async_migration_task` with the options in `ASYNC_MIGRATION_JOB_OPTIONS`: `timeout=0` (opting out of SAQ's 10-second default), a queue `heartbeat` so a job whose worker died is swept and retried instead of holding its deduplication key, and retries with backoff. The job forwards the migration's keep-alive to the queue (`job.update()`).
3. If an older worker receives a job for a migration not yet in its code, `run_async_migration_task` returns `{"status": "deferred", ...}` cleanly without marking the migration `FAILED`.

## Testing Async Migrations

Tests that call `run()` or exercise async migrations alongside `TestClient` should use `@pytest.mark.django_db(transaction=True)`:

```python
import pytest

from app.models import User
from django_lightning.async_migrations import get_registered_async_migrations
from django_lightning.models import AsyncMigration


@pytest.mark.django_db(transaction=True)
async def test_example_backfill_migration():
    await User.objects.acreate(username="legacy1", email="legacy1@example.com", bio="")
    migration_cls = get_registered_async_migrations()["0001_example_backfill"]
    result = await migration_cls().run(override_batch_size=10)

    assert result.status == AsyncMigration.STATUS_COMPLETED
    assert result.processed_count >= 1
```

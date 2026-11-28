"""Building blocks for SAQ background workers in a Django project.

SAQ runs outside Django's request cycle, so two things Django normally does for
you have to be done explicitly:

- ``django.setup()`` must run before tasks touch models. :func:`setup_django`
  does that when the worker process starts.
- Database connections are only recycled by request signals. Without requests, a
  connection that the server closed (idle timeout, failover) stays "open" and the
  next job fails on it. :func:`close_stale_connections` runs around every job.

Use :func:`worker_settings` to assemble the settings dict that the ``saq``
command line expects::

    # myapp/tasks.py
    from saq import Queue
    from django_lightning.worker import worker_settings

    queue = Queue.from_url(REDIS_URL, name="default")
    settings = worker_settings(queue, functions=[send_email])

    # then: python -m saq myapp.tasks.settings
"""

from __future__ import annotations

import logging
import os
from collections.abc import Callable, Sequence
from typing import Any

from asgiref.sync import sync_to_async

logger = logging.getLogger("django_lightning.worker")

# Async data migrations can legitimately run for hours. SAQ's default job timeout
# is 10 seconds, which would cancel every real backfill, so these jobs opt out of
# the wall-clock timeout. Liveness is tracked with a queue heartbeat instead: a
# job whose worker died stops sending it, is swept by the queue and retried,
# rather than holding its deduplication key forever.
ASYNC_MIGRATION_JOB_TIMEOUT = 0
ASYNC_MIGRATION_JOB_HEARTBEAT = 300
ASYNC_MIGRATION_JOB_NAME = "run_async_migration_task"

# Keyword arguments shared by every place that enqueues an async migration job.
ASYNC_MIGRATION_JOB_OPTIONS: dict[str, Any] = {
    "timeout": ASYNC_MIGRATION_JOB_TIMEOUT,
    "heartbeat": ASYNC_MIGRATION_JOB_HEARTBEAT,
    "retries": 3,
    "retry_delay": 30.0,
    "retry_backoff": True,
}


def setup_django(settings_module: str | None = None) -> None:
    """Initialize Django in a worker process. Safe to call more than once."""
    import django

    if settings_module:
        os.environ.setdefault("DJANGO_SETTINGS_MODULE", settings_module)
    django.setup()


async def close_stale_connections(ctx: Any = None) -> None:
    """Drop database connections that are unusable or past their max age."""
    from django.db import close_old_connections

    await sync_to_async(close_old_connections)()


async def run_async_migration_task(
    ctx: Any, *, migration_name: str, batch_size: int | None = None
) -> dict[str, Any]:
    """Job: run one registered async data migration to completion."""
    from django_lightning.async_migrations.base import get_registered_async_migrations

    registered = get_registered_async_migrations()
    if migration_name not in registered:
        # During a rolling deploy an old worker can receive a job for a migration
        # that only exists in the new code. Report it and let a new worker run it.
        return {
            "status": "deferred",
            "message": (
                f"Migration '{migration_name}' is not registered in this worker's code "
                "version; it will run once the rollout completes."
            ),
        }

    # Forward the migration's keep-alive to the queue so the job stays "alive" for
    # as long as batches are progressing.
    job = ctx.get("job") if isinstance(ctx, dict) else None
    on_heartbeat = job.update if job is not None and hasattr(job, "update") else None

    migration = registered[migration_name]()
    migration.stale_after_seconds = min(
        migration.stale_after_seconds, ASYNC_MIGRATION_JOB_HEARTBEAT
    )
    result = await migration.run(override_batch_size=batch_size, on_heartbeat=on_heartbeat)
    return {
        "status": result.status,
        "name": result.name,
        "processed_count": result.processed_count,
        "total_count": result.total_count,
        "error_message": result.error_message,
    }


async def process_pending_async_migrations(ctx: Any) -> dict[str, Any]:
    """Cron job: enqueue every pending, deferred or abandoned async migration.

    Each migration becomes its own job (deduplicated by key) instead of running
    inline, so one long backfill cannot block the scheduler or the others.
    """
    import datetime as dt

    from django.db.models import Q
    from django.utils import timezone

    from django_lightning.async_migrations.base import get_registered_async_migrations
    from django_lightning.models import AsyncMigration

    registered = get_registered_async_migrations()
    queue = ctx.get("queue") if isinstance(ctx, dict) else None
    if queue is None and isinstance(ctx, dict) and ctx.get("worker") is not None:
        queue = ctx["worker"].queue

    stale_before = timezone.now() - dt.timedelta(minutes=15)
    runnable = AsyncMigration.objects.filter(
        Q(status__in=[AsyncMigration.STATUS_PENDING, AsyncMigration.STATUS_DEFERRED])
        | Q(status=AsyncMigration.STATUS_RUNNING, heartbeat_at__lt=stale_before)
    ).values_list("name", flat=True)

    enqueued: list[str] = []
    already_queued: list[str] = []
    async for name in runnable:
        if name not in registered:
            continue
        if queue is None:
            # No queue in context (called directly, e.g. from a test): run inline.
            await registered[name]().run()
            enqueued.append(name)
            continue
        job = await queue.enqueue(
            ASYNC_MIGRATION_JOB_NAME,
            migration_name=name,
            key=f"async-migration:{name}",
            **ASYNC_MIGRATION_JOB_OPTIONS,
        )
        # `None` means a job with this key is already queued or running.
        (enqueued if job is not None else already_queued).append(name)

    return {
        "processed_count": len(enqueued),
        "migrations": enqueued,
        "already_queued": already_queued,
    }


def worker_settings(
    queue: Any,
    *,
    functions: Sequence[Callable[..., Any]] = (),
    cron_jobs: Sequence[Any] = (),
    concurrency: int = 20,
    settings_module: str | None = None,
    async_migrations: bool = True,
    async_migrations_cron: str = "*/5 * * * *",
    **extra: Any,
) -> dict[str, Any]:
    """Build the settings dict for ``python -m saq <module>.settings``.

    Args:
        queue: The ``saq.Queue`` to consume.
        functions: Job functions this worker can run.
        cron_jobs: ``saq.CronJob`` schedules.
        concurrency: Maximum jobs processed at once in this process. Each running
            job that uses the ORM needs a database connection, so keep this within
            what the connection pool can serve.
        settings_module: ``DJANGO_SETTINGS_MODULE`` to default to if unset.
        async_migrations: Register the async data migration job and its scheduler.
        async_migrations_cron: How often pending async migrations are picked up.
        **extra: Passed through to ``saq.Worker`` (e.g. ``shutdown_grace_period_s``).
    """
    from saq import CronJob

    setup_django(settings_module)

    all_functions = list(functions)
    all_cron = list(cron_jobs)
    if async_migrations:
        all_functions += [run_async_migration_task, process_pending_async_migrations]
        all_cron.append(
            CronJob(process_pending_async_migrations, cron=async_migrations_cron, timeout=60)
        )

    return {
        "queue": queue,
        "functions": all_functions,
        "cron_jobs": all_cron,
        "concurrency": concurrency,
        "before_process": close_stale_connections,
        "after_process": close_stale_connections,
        **extra,
    }

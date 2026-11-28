"""Base class, registry and batch runner for background data migrations."""

from __future__ import annotations

import abc
import asyncio
import contextlib
import datetime as dt
import importlib
import logging
import pkgutil
import secrets
import traceback
from collections.abc import Awaitable, Callable
from typing import TYPE_CHECKING

from django.apps import apps
from django.db.models import Q
from django.utils import timezone

if TYPE_CHECKING:
    from django_lightning.models import AsyncMigration

logger = logging.getLogger("django_lightning.async_migrations")

_ASYNC_MIGRATIONS_REGISTRY: dict[str, type[BaseAsyncMigration]] = {}

# Modules inside an app's `async_migrations` package that are framework code,
# not migrations.
_NON_MIGRATION_MODULES = frozenset({"base", "operations"})

# Longest error text stored on the tracking row.
_MAX_ERROR_LENGTH = 10_000


def register_async_migration(cls: type[BaseAsyncMigration]) -> type[BaseAsyncMigration]:
    """Class decorator that adds an async migration to the registry."""
    if not cls.name:
        raise ValueError(
            f"Async migration class {cls.__name__} must define a unique 'name' attribute."
        )
    existing = _ASYNC_MIGRATIONS_REGISTRY.get(cls.name)
    if existing is not None and existing is not cls:
        # Re-importing the same module (autoreload, repeated discovery) must stay
        # idempotent; only a genuinely different class under the same name is an error.
        same_definition = (
            existing.__module__ == cls.__module__ and existing.__qualname__ == cls.__qualname__
        )
        if not same_definition:
            raise ValueError(f"Async migration with name '{cls.name}' is already registered.")
    _ASYNC_MIGRATIONS_REGISTRY[cls.name] = cls
    return cls


Heartbeat = Callable[[], Awaitable[object]]


class AsyncMigrationOwnershipLostError(RuntimeError):
    """This run no longer owns the migration: another run has taken it over."""

    def __init__(self, name: str) -> None:
        super().__init__(f"Async migration '{name}' is now owned by another run.")


class BaseAsyncMigration(abc.ABC):
    """A resumable data migration processed in batches outside the deploy path.

    Subclasses implement :meth:`get_total_count` and :meth:`process_batch`. The
    runner checkpoints progress after every batch, so a crashed or cancelled run
    resumes where it stopped instead of starting over.
    """

    name: str = ""
    description: str = ""
    batch_size: int = 1000

    #: "app_label.migration_name" of a schema migration that must be applied first.
    depends_on_django_migration: str | None = None
    #: Name of another async migration that must have completed first.
    depends_on_async_migration: str | None = None

    #: Seconds to pause between batches, to leave headroom for live traffic.
    pause_between_batches: float = 0.0
    #: A RUNNING row whose heartbeat is older than this is treated as abandoned
    #: (its worker crashed or was killed) and may be taken over by another worker.
    stale_after_seconds: int = 900

    @abc.abstractmethod
    async def get_total_count(self) -> int:
        """Return how many records still need processing (an estimate is fine)."""

    @abc.abstractmethod
    async def process_batch(self, offset: int, limit: int) -> int:
        """Process up to ``limit`` records and return how many were handled.

        Return 0 when nothing is left. ``offset`` is the number of records handled
        so far; migrations that select "rows still needing work" can ignore it.
        Each batch must be idempotent: a batch may run again after a crash.
        """

    async def check_dependencies_met(self) -> tuple[bool, str]:
        """Whether the declared schema and async migration dependencies are satisfied."""
        from asgiref.sync import sync_to_async

        from django_lightning.models import AsyncMigration

        if self.depends_on_django_migration:
            app_label, _, migration_name = self.depends_on_django_migration.partition(".")
            if not app_label or not migration_name:
                return (
                    False,
                    "depends_on_django_migration must be 'app_label.migration_name', got "
                    f"'{self.depends_on_django_migration}'.",
                )
            from django.db import connection
            from django.db.migrations.recorder import MigrationRecorder

            applied = await sync_to_async(MigrationRecorder(connection).applied_migrations)()
            if (app_label, migration_name) not in applied:
                return (
                    False,
                    f"Required Django schema migration '{self.depends_on_django_migration}' "
                    "has not been applied yet.",
                )

        if self.depends_on_async_migration:
            completed = await AsyncMigration.objects.filter(
                name=self.depends_on_async_migration,
                status=AsyncMigration.STATUS_COMPLETED,
            ).aexists()
            if not completed:
                return (
                    False,
                    f"Required async data migration '{self.depends_on_async_migration}' "
                    "is not completed.",
                )

        return (True, "")

    async def _claim(self, batch_size: int) -> str | None:
        """Atomically take ownership of this migration (compare-and-swap on status).

        Returns the claim token of the new run, or ``None`` if another run owns the
        row. Exactly one caller wins, so the cron job, a manual enqueue and a
        direct call can never process the same migration concurrently.
        """
        from django_lightning.models import AsyncMigration

        now = timezone.now()
        stale_before = now - dt.timedelta(seconds=self.stale_after_seconds)
        claimable = Q(
            status__in=[
                AsyncMigration.STATUS_PENDING,
                AsyncMigration.STATUS_DEFERRED,
                AsyncMigration.STATUS_FAILED,
            ]
        ) | (
            Q(status=AsyncMigration.STATUS_RUNNING)
            & (
                Q(heartbeat_at__lt=stale_before)
                | Q(heartbeat_at__isnull=True, started_at__lt=stale_before)
            )
        )
        token = secrets.token_hex(16)
        claimed = await AsyncMigration.objects.filter(claimable, name=self.name).aupdate(
            status=AsyncMigration.STATUS_RUNNING,
            claim_token=token,
            batch_size=batch_size,
            started_at=now,
            heartbeat_at=now,
            completed_at=None,
            error_message="",
        )
        return token if claimed else None

    async def _write(self, token: str, **changes) -> None:
        """Record progress, but only while this run still owns the migration.

        Raises:
            AsyncMigrationOwnershipLostError: Another run has taken the migration over.
        """
        from django_lightning.models import AsyncMigration

        updated = await AsyncMigration.objects.filter(
            name=self.name, status=AsyncMigration.STATUS_RUNNING, claim_token=token
        ).aupdate(updated_at=timezone.now(), **changes)
        if not updated:
            raise AsyncMigrationOwnershipLostError(self.name)

    async def _keep_alive(self, token: str, on_heartbeat: Heartbeat | None) -> None:
        """Refresh the heartbeat while a batch is in progress.

        Batches are only checkpointed when they finish, so without this a single
        slow batch (or a slow ``get_total_count``) would look like a dead worker
        and get taken over while still running.
        """
        from django_lightning.models import AsyncMigration

        interval = max(self.stale_after_seconds / 4, 0.05)
        while True:
            await asyncio.sleep(interval)
            await AsyncMigration.objects.filter(
                name=self.name, status=AsyncMigration.STATUS_RUNNING, claim_token=token
            ).aupdate(heartbeat_at=timezone.now())
            if on_heartbeat is not None:
                await on_heartbeat()

    async def run(
        self,
        override_batch_size: int | None = None,
        *,
        on_heartbeat: Heartbeat | None = None,
    ) -> AsyncMigration:
        """Run the migration to completion in batches, recording progress as it goes.

        Args:
            override_batch_size: Batch size for this run instead of ``batch_size``.
            on_heartbeat: Optional coroutine function called periodically while the
                run is alive (a job queue's own liveness signal, for example).
        """
        from django_lightning.models import AsyncMigration

        batch_size = override_batch_size or self.batch_size
        if batch_size <= 0:
            raise ValueError("batch_size must be a positive integer")

        record, _ = await AsyncMigration.objects.aget_or_create(
            name=self.name,
            defaults={"status": AsyncMigration.STATUS_PENDING, "batch_size": batch_size},
        )
        if record.status == AsyncMigration.STATUS_COMPLETED:
            logger.info("Async migration '%s' has already completed; skipping.", self.name)
            return record

        deps_met, reason = await self.check_dependencies_met()
        if not deps_met:
            # Only park a migration nobody is running; never clobber a live RUNNING row.
            await AsyncMigration.objects.filter(
                name=self.name,
                status__in=[
                    AsyncMigration.STATUS_PENDING,
                    AsyncMigration.STATUS_DEFERRED,
                    AsyncMigration.STATUS_FAILED,
                ],
            ).aupdate(status=AsyncMigration.STATUS_DEFERRED, error_message=reason)
            logger.warning("Async migration '%s' deferred: %s", self.name, reason)
            return await AsyncMigration.objects.aget(name=self.name)

        token = await self._claim(batch_size)
        if token is None:
            current = await AsyncMigration.objects.aget(name=self.name)
            logger.info(
                "Async migration '%s' is already %s; not starting another run.",
                self.name,
                current.status,
            )
            return current

        record = await AsyncMigration.objects.aget(name=self.name)
        processed = record.processed_count
        keep_alive = asyncio.create_task(self._keep_alive(token, on_heartbeat))

        try:
            # total_count is rows already processed plus rows still remaining. The loop
            # ends only when process_batch reports no more work, so a resumed run can
            # never be marked COMPLETED while unprocessed rows remain.
            remaining = await self.get_total_count()
            total = processed + max(remaining, 0)
            await self._write(token, total_count=total)

            while True:
                count = await self.process_batch(offset=processed, limit=batch_size)
                if count <= 0:
                    break

                processed += count
                total = max(total, processed)
                await self._write(
                    token,
                    processed_count=processed,
                    total_count=total,
                    heartbeat_at=timezone.now(),
                )
                # Always yield to the event loop between batches so a long backfill
                # cannot starve other jobs in the same worker.
                await asyncio.sleep(self.pause_between_batches)

            await self._write(
                token,
                status=AsyncMigration.STATUS_COMPLETED,
                processed_count=processed,
                total_count=max(total, processed),
                completed_at=timezone.now(),
            )
            logger.info(
                "Async migration '%s' completed; processed %d records.", self.name, processed
            )
        except AsyncMigrationOwnershipLostError:
            # Another run took over (this one stalled past the stale window). Stop
            # without touching the row: it belongs to the new owner now.
            logger.warning(
                "Async migration '%s' was taken over by another run; stopping this one "
                "after %d records.",
                self.name,
                processed,
            )
        except asyncio.CancelledError:
            # Worker shutdown or job timeout. Progress is checkpointed, so release the
            # claim and let the next run resume; shield the write from the cancellation.
            await asyncio.shield(
                AsyncMigration.objects.filter(
                    name=self.name, status=AsyncMigration.STATUS_RUNNING, claim_token=token
                ).aupdate(
                    status=AsyncMigration.STATUS_PENDING,
                    claim_token=AsyncMigration.UNCLAIMED,
                    error_message="Interrupted before completion; will resume.",
                )
            )
            logger.warning(
                "Async migration '%s' interrupted after %d records; it will resume.",
                self.name,
                processed,
            )
            raise
        except Exception as exc:
            await AsyncMigration.objects.filter(
                name=self.name, status=AsyncMigration.STATUS_RUNNING, claim_token=token
            ).aupdate(
                status=AsyncMigration.STATUS_FAILED,
                error_message=f"{exc}\n{traceback.format_exc()}"[:_MAX_ERROR_LENGTH],
            )
            logger.exception("Async migration '%s' failed.", self.name)
            raise
        finally:
            keep_alive.cancel()
            with contextlib.suppress(asyncio.CancelledError, Exception):
                await keep_alive

        return await AsyncMigration.objects.aget(name=self.name)


def discover_async_migrations() -> None:
    """Import every module in each installed app's ``async_migrations`` package."""
    for app_config in apps.get_app_configs():
        package_name = f"{app_config.name}.async_migrations"
        try:
            package = importlib.import_module(package_name)
        except ModuleNotFoundError as exc:
            if exc.name == package_name:
                continue  # this app simply has no async migrations
            raise  # a real import error inside the package must not be hidden
        for _, module_name, is_pkg in pkgutil.iter_modules(getattr(package, "__path__", [])):
            if is_pkg or module_name in _NON_MIGRATION_MODULES or module_name.startswith("_"):
                continue
            importlib.import_module(f"{package_name}.{module_name}")


def get_registered_async_migrations() -> dict[str, type[BaseAsyncMigration]]:
    """Discover and return all registered async migrations, ordered by name."""
    discover_async_migrations()
    return dict(sorted(_ASYNC_MIGRATIONS_REGISTRY.items()))


def run_async_migration_sync(name: str, batch_size: int | None = None) -> AsyncMigration:
    """Run a registered async migration from synchronous code.

    Works both outside an event loop and from sync code called by one (in which
    case the migration runs on a helper thread with its own loop).
    """
    import concurrent.futures

    registered = get_registered_async_migrations()
    if name not in registered:
        raise ValueError(f"Async migration '{name}' not found. Registered: {list(registered)}")

    instance = registered[name]()

    try:
        asyncio.get_running_loop()
    except RuntimeError:
        return asyncio.run(instance.run(override_batch_size=batch_size))

    with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
        return executor.submit(asyncio.run, instance.run(override_batch_size=batch_size)).result()

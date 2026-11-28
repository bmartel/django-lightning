"""Inspect, run or enqueue background data migrations.

Usage:
    python manage.py async_migrate --list
    python manage.py async_migrate --run 0001_example_backfill
    python manage.py async_migrate --enqueue 0001_example_backfill
    python manage.py async_migrate --all
"""

import asyncio
from typing import Any

from django.core.management.base import BaseCommand, CommandError
from django.utils.module_loading import import_string

from django_lightning.async_migrations.base import get_registered_async_migrations
from django_lightning.conf import get_setting
from django_lightning.models import AsyncMigration
from django_lightning.worker import ASYNC_MIGRATION_JOB_NAME, ASYNC_MIGRATION_JOB_OPTIONS


class Command(BaseCommand):
    help = "Manage and execute asynchronous background data migrations."

    def add_arguments(self, parser):
        action = parser.add_mutually_exclusive_group()
        action.add_argument(
            "--list",
            action="store_true",
            help="List registered async migrations and their status (default action).",
        )
        action.add_argument(
            "--run",
            type=str,
            metavar="MIGRATION_NAME",
            help="Run the named async migration in this process and wait for it.",
        )
        action.add_argument(
            "--enqueue",
            type=str,
            metavar="MIGRATION_NAME",
            help="Enqueue the named async migration for a background worker.",
        )
        action.add_argument(
            "--all",
            action="store_true",
            help="Run every registered migration that has not completed, in name order.",
        )
        parser.add_argument(
            "--batch-size",
            type=int,
            default=None,
            help="Override the migration's batch size.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        registered = get_registered_async_migrations()
        batch_size = options["batch_size"]
        if batch_size is not None and batch_size <= 0:
            raise CommandError("--batch-size must be a positive integer.")

        if options["enqueue"]:
            self._execute_async(
                self._enqueue_migration(self._lookup(registered, options["enqueue"]), batch_size)
            )
        elif options["run"]:
            name = self._lookup(registered, options["run"])
            self._execute_async(self._run_single_migration(registered[name], batch_size))
        elif options["all"]:
            self._execute_async(self._run_all_migrations(registered, batch_size))
        else:
            self._execute_async(self._list_migrations(registered))

    @staticmethod
    def _lookup(registered: dict, name: str) -> str:
        if name not in registered:
            raise CommandError(
                f"Async migration '{name}' not found. Registered: {list(registered)}"
            )
        return name

    def _execute_async(self, coro):
        """Run a coroutine whether or not this thread already has a running loop."""
        try:
            asyncio.get_running_loop()
        except RuntimeError:
            return asyncio.run(coro)

        # Called from inside a loop (e.g. an async test): use a helper thread.
        import concurrent.futures

        with concurrent.futures.ThreadPoolExecutor(max_workers=1) as executor:
            return executor.submit(asyncio.run, coro).result()

    async def _list_migrations(self, registered: dict) -> None:
        self.stdout.write(self.style.MIGRATE_HEADING("Registered async data migrations:"))
        self.stdout.write("-" * 80)
        self.stdout.write(f"{'Name':<30} {'Status':<12} {'Progress':<15} {'Batch':<8} Description")
        self.stdout.write("-" * 80)

        records = {m.name: m async for m in AsyncMigration.objects.all()}
        styles = {
            AsyncMigration.STATUS_COMPLETED: self.style.SUCCESS,
            AsyncMigration.STATUS_RUNNING: self.style.WARNING,
            AsyncMigration.STATUS_FAILED: self.style.ERROR,
        }

        for name, cls in registered.items():
            record = records.get(name)
            status = record.status if record else AsyncMigration.STATUS_PENDING
            progress = f"{record.processed_count}/{record.total_count}" if record else "0/0"
            batch = record.batch_size if record else cls.batch_size
            description = cls.description or (cls.__doc__ or "").strip().splitlines()[0:1]
            if isinstance(description, list):
                description = description[0] if description else ""
            # Pad before styling: ANSI colour codes would otherwise skew the columns.
            styled_status = styles.get(status, self.style.NOTICE)(f"{status:<12}")
            self.stdout.write(f"{name:<30} {styled_status} {progress:<15} {batch:<8} {description}")
        self.stdout.write("-" * 80)

    async def _run_single_migration(self, migration_cls: type, batch_size: int | None) -> None:
        instance = migration_cls()
        self.stdout.write(self.style.NOTICE(f"Starting async migration '{instance.name}'..."))
        try:
            result = await instance.run(override_batch_size=batch_size)
        except Exception as exc:
            raise CommandError(f"Async migration '{instance.name}' failed: {exc}") from exc

        if result.status == AsyncMigration.STATUS_COMPLETED:
            self.stdout.write(
                self.style.SUCCESS(
                    f"Async migration '{instance.name}' completed "
                    f"({result.processed_count}/{result.total_count} processed)."
                )
            )
        elif result.status == AsyncMigration.STATUS_DEFERRED:
            raise CommandError(
                f"Async migration '{instance.name}' was deferred: {result.error_message}"
            )
        elif result.status == AsyncMigration.STATUS_RUNNING:
            self.stdout.write(
                self.style.WARNING(
                    f"Async migration '{instance.name}' is already running in another process."
                )
            )
        else:
            raise CommandError(
                f"Async migration '{instance.name}' ended as {result.status}: "
                f"{result.error_message}"
            )

    async def _enqueue_migration(self, name: str, batch_size: int | None) -> None:
        queue_path = get_setting("WORKER_QUEUE")
        if not queue_path:
            raise CommandError(
                "No worker queue is configured. Set LIGHTNING['WORKER_QUEUE'] to the dotted "
                "path of your saq.Queue (for example 'app.tasks.queue')."
            )
        queue = import_string(queue_path)
        try:
            job = await queue.enqueue(
                ASYNC_MIGRATION_JOB_NAME,
                migration_name=name,
                batch_size=batch_size,
                key=f"async-migration:{name}",
                **ASYNC_MIGRATION_JOB_OPTIONS,
            )
        finally:
            await queue.disconnect()
        if job is None:
            self.stdout.write(
                self.style.WARNING(f"Async migration '{name}' is already enqueued or running.")
            )
        else:
            self.stdout.write(
                self.style.SUCCESS(f"Enqueued async migration '{name}' (job {job.id}).")
            )

    async def _run_all_migrations(self, registered: dict, batch_size: int | None) -> None:
        for name, cls in registered.items():
            record = await AsyncMigration.objects.filter(name=name).afirst()
            if record and record.status == AsyncMigration.STATUS_COMPLETED:
                self.stdout.write(self.style.SUCCESS(f"Skipping completed migration '{name}'."))
                continue
            # Raises CommandError on failure, which stops the run with a non-zero exit.
            await self._run_single_migration(cls, batch_size)

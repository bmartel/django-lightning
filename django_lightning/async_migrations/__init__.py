"""Two-phase data migrations: schema changes ship with the deploy, backfills run after.

Define a migration in ``<your_app>/async_migrations/<name>.py``::

    from django_lightning.async_migrations import BaseAsyncMigration, register_async_migration

    @register_async_migration
    class BackfillSlugs(BaseAsyncMigration):
        name = "0001_backfill_slugs"

        async def get_total_count(self) -> int: ...
        async def process_batch(self, offset: int, limit: int) -> int: ...

Modules in the ``async_migrations`` package of every installed app are discovered
automatically.
"""

from django_lightning.async_migrations.base import (
    BaseAsyncMigration,
    discover_async_migrations,
    get_registered_async_migrations,
    register_async_migration,
    run_async_migration_sync,
)
from django_lightning.async_migrations.operations import RunAsyncMigration

__all__ = [
    "BaseAsyncMigration",
    "RunAsyncMigration",
    "discover_async_migrations",
    "get_registered_async_migrations",
    "register_async_migration",
    "run_async_migration_sync",
]

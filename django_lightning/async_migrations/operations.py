"""Custom Django Migration Operations for Async Migrations.

Allows standard Django migrations (app/migrations/*.py) to trigger or enqueue
asynchronous background data migrations.
"""

from typing import Any

from django.db.migrations.operations.base import Operation


class RunAsyncMigration(Operation):
    """Django migration operation to enqueue or execute an Async Migration.

    Usage in Django migration file:
        from django_lightning.async_migrations import RunAsyncMigration

        class Migration(migrations.Migration):
            dependencies = [("django_lightning", "0001_initial")]

            operations = [
                RunAsyncMigration("0001_example_backfill", sync=False),
            ]

    Parameters:
        name: Unique name of the registered async migration class.
        sync: If False (default), registers the async migration as PENDING for
              post-rollout background execution by SAQ workers.
              If True, executes the async migration synchronously during `manage.py migrate`.
    """

    reduces_to_sql = False

    def __init__(self, name: str, sync: bool = False):
        self.name = name
        self.sync = sync

    def deconstruct(self) -> tuple[str, list[Any], dict[str, Any]]:
        kwargs: dict[str, Any] = {"name": self.name}
        if self.sync:
            kwargs["sync"] = self.sync
        return (
            f"{self.__class__.__module__}.{self.__class__.__name__}",
            [],
            kwargs,
        )

    def state_forwards(self, app_label: str, state: Any) -> None:
        pass

    def database_forwards(
        self, app_label: str, schema_editor: Any, from_state: Any, to_state: Any
    ) -> None:
        from django_lightning.async_migrations.base import (
            get_registered_async_migrations,
            run_async_migration_sync,
        )

        registered = get_registered_async_migrations()

        if self.name not in registered:
            raise ValueError(
                f"RunAsyncMigration refers to unregistered async migration '{self.name}'. "
                f"Registered migrations: {list(registered.keys())}"
            )

        if self.sync:
            # Runs the migration's real code now, which records progress in the
            # django_lightning tracking table; that table must already exist.
            tables = schema_editor.connection.introspection.table_names()
            if "django_lightning_asyncmigration" not in tables:
                raise RuntimeError(
                    f"RunAsyncMigration('{self.name}', sync=True) needs the django_lightning "
                    "tables. Add ('django_lightning', '0001_initial') to this migration's "
                    "dependencies."
                )
            run_async_migration_sync(self.name)
        else:
            # Register as PENDING for post-rollout execution by a background worker.
            # Use the historical model and the migration's own connection so this
            # also works on non-default databases and inside the migration transaction.
            tracker = None
            # Projects created before the tracking model moved into django_lightning
            # still have it under their own app label at this point in history.
            for label in ("django_lightning", app_label):
                try:
                    tracker = to_state.apps.get_model(label, "AsyncMigration")
                    break
                except LookupError:
                    continue
            if tracker is None:
                from django_lightning.models import AsyncMigration

                tracker = AsyncMigration
            tracker.objects.using(schema_editor.connection.alias).get_or_create(
                name=self.name,
                defaults={
                    "status": "PENDING",
                    "batch_size": registered[self.name].batch_size,
                },
            )

    def database_backwards(
        self, app_label: str, schema_editor: Any, from_state: Any, to_state: Any
    ) -> None:
        # Reversing an async migration registration is a no-op to preserve data logs
        pass

    def describe(self) -> str:
        mode = "synchronously" if self.sync else "asynchronously via background worker"
        return f"Run Async Migration '{self.name}' ({mode})"

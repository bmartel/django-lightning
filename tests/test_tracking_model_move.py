"""The async-migration tracking model moved from the starter app into django_lightning.

Upgrading an existing database must carry the progress rows across unchanged, so
no backfill is re-run and its history is kept.
"""

import datetime as dt

import pytest
from django.db import connection
from django.db.migrations.executor import MigrationExecutor

BEFORE = [("app", "0008_remove_tenantmember_tenant_member_user_idx_and_more")]
AFTER = [("app", "0009_move_asyncmigration_to_django_lightning")]
LATEST_LIGHTNING = [("django_lightning", "0001_initial")]

OLD_CREATED = dt.datetime(2025, 1, 2, 3, 4, 5, tzinfo=dt.UTC)
OLD_UPDATED = dt.datetime(2025, 2, 3, 4, 5, 6, tzinfo=dt.UTC)


def _migrate(targets):
    executor = MigrationExecutor(connection)
    executor.migrate(targets)
    executor.loader.build_graph()
    return executor.loader.project_state(targets).apps


@pytest.mark.django_db(transaction=True)
def test_progress_rows_survive_the_move_in_both_directions():
    try:
        old_apps = _migrate(BEFORE + LATEST_LIGHTNING)
        legacy = old_apps.get_model("app", "AsyncMigration")
        legacy.objects.create(
            name="0001_example_backfill",
            status="COMPLETED",
            batch_size=250,
            processed_count=1234,
            total_count=1234,
        )
        legacy.objects.create(name="0002_half_done", status="FAILED", processed_count=40)
        # Timestamps as an old database would have them.
        legacy.objects.update(created_at=OLD_CREATED, updated_at=OLD_UPDATED)

        new_apps = _migrate(AFTER)
        moved = new_apps.get_model("django_lightning", "AsyncMigration")
        rows = {row.name: row for row in moved.objects.all()}
        assert set(rows) == {"0001_example_backfill", "0002_half_done"}
        done = rows["0001_example_backfill"]
        assert (done.status, done.batch_size, done.processed_count) == ("COMPLETED", 250, 1234)
        assert rows["0002_half_done"].processed_count == 40
        # History is preserved, not reset to the time of the upgrade.
        assert done.created_at == OLD_CREATED
        assert done.updated_at == OLD_UPDATED
        assert "app_asyncmigration" not in connection.introspection.table_names()

        # Reversing restores the old table with the same rows.
        reverted = _migrate(BEFORE + LATEST_LIGHTNING)
        restored = reverted.get_model("app", "AsyncMigration")
        assert set(restored.objects.values_list("name", flat=True)) == set(rows)
        assert restored.objects.get(name="0001_example_backfill").created_at == OLD_CREATED

        # Re-applying does not duplicate rows that already exist in the new table.
        final_apps = _migrate(AFTER)
        final = final_apps.get_model("django_lightning", "AsyncMigration")
        assert final.objects.count() == 2
    finally:
        _migrate(MigrationExecutor(connection).loader.graph.leaf_nodes())

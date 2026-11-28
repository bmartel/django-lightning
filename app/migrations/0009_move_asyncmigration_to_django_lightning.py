"""Move async migration tracking into the reusable ``django_lightning`` app.

Existing progress rows are copied to the new table before the old model is
dropped, so no migration is re-run after upgrading.
"""

from django.db import migrations, models

_FIELDS = (
    "name",
    "status",
    "batch_size",
    "processed_count",
    "total_count",
    "error_message",
    "started_at",
    "completed_at",
    "created_at",
    "updated_at",
)


def _copy(source, target, alias):
    existing = set(target.objects.using(alias).values_list("name", flat=True))
    rows = [row for row in source.objects.using(alias).iterator() if row.name not in existing]
    target.objects.using(alias).bulk_create(
        [target(**{field: getattr(row, field) for field in _FIELDS}) for row in rows],
        batch_size=500,
    )
    # auto_now/auto_now_add overwrite both timestamps on insert; restore the originals
    # (QuerySet.update() does not trigger them).
    for row in rows:
        target.objects.using(alias).filter(name=row.name).update(
            created_at=row.created_at, updated_at=row.updated_at
        )


def copy_forward(apps, schema_editor):
    _copy(
        apps.get_model("app", "AsyncMigration"),
        apps.get_model("django_lightning", "AsyncMigration"),
        schema_editor.connection.alias,
    )


def copy_backward(apps, schema_editor):
    _copy(
        apps.get_model("django_lightning", "AsyncMigration"),
        apps.get_model("app", "AsyncMigration"),
        schema_editor.connection.alias,
    )


class Migration(migrations.Migration):
    dependencies = [
        ("app", "0008_remove_tenantmember_tenant_member_user_idx_and_more"),
        ("django_lightning", "0001_initial"),
    ]

    operations = [
        migrations.RunPython(copy_forward, copy_backward),
        migrations.DeleteModel(name="AsyncMigration"),
        migrations.AlterModelOptions(
            name="apikey",
            options={"ordering": ["-created_at"], "verbose_name": "API key"},
        ),
        # A boolean column is too unselective for its own index to be used; key
        # lookups go through the unique index on key_hash.
        migrations.AlterField(
            model_name="apikey",
            name="is_active",
            field=models.BooleanField(default=True),
        ),
    ]

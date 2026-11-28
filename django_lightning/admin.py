from django.contrib import admin

from django_lightning.models import AsyncMigration


@admin.register(AsyncMigration)
class AsyncMigrationAdmin(admin.ModelAdmin):
    """Read-only view of background data migrations, with a manual retry action."""

    list_display = (
        "name",
        "status",
        "processed_count",
        "total_count",
        "batch_size",
        "started_at",
        "heartbeat_at",
        "completed_at",
    )
    list_filter = ("status", "created_at")
    search_fields = ("name", "error_message")
    readonly_fields = (
        "name",
        "status",
        "processed_count",
        "total_count",
        "error_message",
        "started_at",
        "completed_at",
        "heartbeat_at",
        "created_at",
        "updated_at",
    )
    actions = ("mark_pending",)

    def has_add_permission(self, request) -> bool:
        # Rows are created by the migration framework, never by hand.
        return False

    @admin.action(description="Reset selected failed or deferred migrations to pending")
    def mark_pending(self, request, queryset) -> None:
        # Never touch a RUNNING row: resetting a live run would invite a second
        # worker to start alongside it. Abandoned runs are reclaimed automatically
        # once their heartbeat goes stale.
        resettable = queryset.filter(
            status__in=[AsyncMigration.STATUS_FAILED, AsyncMigration.STATUS_DEFERRED]
        )
        updated = resettable.update(
            status=AsyncMigration.STATUS_PENDING,
            error_message="",
            claim_token=AsyncMigration.UNCLAIMED,
        )
        skipped = queryset.count() - updated
        note = f" {skipped} left unchanged (running, pending or completed)." if skipped else ""
        self.message_user(request, f"{updated} migration(s) reset to pending.{note}")

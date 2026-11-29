from django.contrib import admin
from django.http import HttpResponseRedirect
from django.urls import reverse

from django_lightning.admin_ui import charts
from django_lightning.models import AdminSettings, AsyncMigration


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
    lightning_charts = (charts.Breakdown("status", title="Migrations by status"),)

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


@admin.register(AdminSettings)
class AdminSettingsAdmin(admin.ModelAdmin):
    """The settings of the admin interface: one record, edited in place.

    Changes are logged like any other (the record's history shows who changed
    what), and saving clears the admin's cache.
    """

    # Lightning Admin opens this record directly instead of a one-row list.
    lightning_singleton_pk = AdminSettings.SINGLETON_PK
    lightning_charts = ()
    fieldsets = (
        (
            "Caching",
            {
                "description": (
                    "Counts and charts are kept for the times below, per user. Anything "
                    "saved through the admin clears them at once; changes made elsewhere "
                    "appear when they expire or when you refresh the home page. Saving "
                    "these settings also clears the cache."
                ),
                "fields": ("dashboard_cache_seconds", "charts_cache_seconds"),
            },
        ),
    )

    def has_add_permission(self, request) -> bool:
        # The migration creates the record; it can only be re-created if missing.
        return not AdminSettings.objects.exists()

    def has_delete_permission(self, request, obj=None) -> bool:
        return False

    def _stay(self, request) -> HttpResponseRedirect:
        url = reverse(
            "admin:django_lightning_adminsettings_change",
            args=(AdminSettings.SINGLETON_PK,),
            current_app=self.admin_site.name,
        )
        return HttpResponseRedirect(url)

    def response_change(self, request, obj):
        super().response_change(request, obj)
        return self._stay(request)

    def response_add(self, request, obj, post_url_continue=None):
        super().response_add(request, obj, post_url_continue)
        return self._stay(request)

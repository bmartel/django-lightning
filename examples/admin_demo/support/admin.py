from __future__ import annotations

from django.contrib import admin
from django.utils import timezone

from django_lightning.admin_ui import charts

from .models import SupportTicket


@admin.register(SupportTicket)
class SupportTicketAdmin(admin.ModelAdmin):
    list_display = (
        "reference",
        "subject",
        "customer_name",
        "category",
        "status",
        "priority",
        "assigned_to",
        "is_escalated",
        "created_at",
    )
    list_filter = ("status", "priority", "category", "is_escalated")
    list_select_related = ("customer", "assigned_to", "order")
    search_fields = ("reference", "subject", "customer__full_name", "order__order_number")
    date_hierarchy = "created_at"
    autocomplete_fields = ("customer", "order")
    readonly_fields = ("created_at",)
    actions = ("mark_resolved",)

    fieldsets = (
        (
            "Ticket",
            {
                "fields": (
                    ("reference", "status"),
                    "subject",
                    ("category", "priority"),
                    "is_escalated",
                ),
            },
        ),
        (
            "Context",
            {
                "fields": ("customer", "order", "assigned_to", "summary"),
            },
        ),
        (
            "Timeline",
            {
                "fields": (("created_at", "resolved_at"),),
            },
        ),
    )

    lightning_charts = (
        charts.TimeSeries("created_at", title="Tickets per day", periods=30),
        charts.Breakdown("status", title="Tickets by status"),
        charts.Breakdown("category", title="Tickets by category"),
    )

    @admin.display(description="Customer", ordering="customer__full_name")
    def customer_name(self, obj: SupportTicket) -> str:
        return obj.customer.full_name

    @admin.action(description="Resolve selected tickets")
    def mark_resolved(self, request, queryset) -> None:
        updated = queryset.exclude(status=SupportTicket.Status.RESOLVED).update(
            status=SupportTicket.Status.RESOLVED,
            resolved_at=timezone.now(),
        )
        self.message_user(request, f"{updated} ticket(s) marked as resolved.")

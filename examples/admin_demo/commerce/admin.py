from __future__ import annotations

from django.contrib import admin
from django.db.models import Count, IntegerField, OuterRef, Subquery, Sum
from django.db.models.functions import Coalesce

from django_lightning.admin_ui import charts

from .models import Customer, Order, OrderItem, ShipmentEvent


@admin.register(Customer)
class CustomerAdmin(admin.ModelAdmin):
    list_display = (
        "full_name",
        "email",
        "company",
        "tier",
        "region",
        "formatted_ltv",
        "is_verified",
        "joined_at",
    )
    list_filter = ("tier", "region", "is_verified")
    search_fields = ("full_name", "email", "company")
    date_hierarchy = "joined_at"
    readonly_fields = ("lifetime_value", "joined_at")

    fieldsets = (
        (
            "Contact",
            {"fields": ("full_name", "email", "company")},
        ),
        (
            "Account classification",
            {"fields": (("tier", "region"), "is_verified", ("lifetime_value", "joined_at"))},
        ),
        (
            "Account notes",
            {"classes": ("collapse",), "fields": ("notes",)},
        ),
    )

    lightning_charts = (
        charts.TimeSeries("joined_at", title="New customers", period="week", periods=12),
        charts.Breakdown("tier", title="Customers by tier"),
        charts.Breakdown("region", title="Customers by region"),
    )

    @admin.display(description="Lifetime value", ordering="lifetime_value")
    def formatted_ltv(self, obj: Customer) -> str:
        return f"${obj.lifetime_value:,.2f}"


class OrderItemInline(admin.TabularInline):
    model = OrderItem
    extra = 0
    autocomplete_fields = ("product",)
    readonly_fields = ("formatted_line_total",)
    fields = ("product", "quantity", "unit_price", "formatted_line_total")

    @admin.display(description="Line total")
    def formatted_line_total(self, obj: OrderItem) -> str:
        if obj.pk is None:
            return "—"
        return f"${obj.line_total:,.2f}"


class ShipmentEventInline(admin.StackedInline):
    model = ShipmentEvent
    extra = 0
    fields = (("status", "carrier"), ("location", "recorded_at"), "note")


@admin.register(Order)
class OrderAdmin(admin.ModelAdmin):
    list_display = (
        "order_number",
        "customer_name",
        "status",
        "channel",
        "item_count",
        "formatted_total",
        "is_gift",
        "placed_at",
    )
    list_filter = ("status", "channel", "priority", "is_gift")
    list_select_related = ("customer",)
    search_fields = (
        "order_number",
        "customer__full_name",
        "customer__email",
        "shipping_address",
    )
    search_help_text = "Search by order number, customer name, email, or destination."
    date_hierarchy = "placed_at"
    autocomplete_fields = ("customer",)
    radio_fields = {"priority": admin.HORIZONTAL}
    readonly_fields = ("placed_at", "updated_at")
    inlines = (OrderItemInline, ShipmentEventInline)
    actions = ("mark_shipped", "mark_delivered")

    fieldsets = (
        (
            "Order summary",
            {
                "fields": (
                    ("order_number", "status"),
                    "customer",
                    ("channel", "is_gift"),
                    "priority",
                ),
            },
        ),
        (
            "Financials",
            {
                "description": "Amounts are recorded in USD at the time of checkout.",
                "fields": (("subtotal", "tax", "total"),),
            },
        ),
        (
            "Delivery & scheduling",
            {
                "fields": (
                    ("ship_by", "pickup_window"),
                    "shipping_address",
                ),
            },
        ),
        (
            "Internal notes & metadata",
            {
                "classes": ("collapse",),
                "fields": ("fulfillment_notes", "metadata", ("placed_at", "updated_at")),
            },
        ),
    )

    lightning_charts = (
        charts.TimeSeries("placed_at", title="Orders per day", dashboard=True),
        charts.TimeSeries(
            "placed_at",
            aggregate=Sum("total"),
            period="week",
            periods=12,
            kind="column",
            title="Weekly revenue ($)",
            dashboard=True,
        ),
        charts.Breakdown("status", title="Orders by status"),
    )

    def get_queryset(self, request):
        item_counts = (
            OrderItem.objects.filter(order=OuterRef("pk"))
            .values("order")
            .annotate(total_items=Count("pk"))
            .values("total_items")[:1]
        )
        return (
            super()
            .get_queryset(request)
            .annotate(_item_count=Coalesce(Subquery(item_counts, output_field=IntegerField()), 0))
        )

    @admin.display(description="Customer", ordering="customer__full_name")
    def customer_name(self, obj: Order) -> str:
        return obj.customer.full_name

    @admin.display(description="Items", ordering="_item_count")
    def item_count(self, obj: Order) -> int:
        return getattr(obj, "_item_count", 0)

    @admin.display(description="Total", ordering="total")
    def formatted_total(self, obj: Order) -> str:
        return f"${obj.total:,.2f}"

    @admin.action(description="Mark selected orders as shipped")
    def mark_shipped(self, request, queryset) -> None:
        updated = queryset.filter(status__in=[Order.Status.PAID, Order.Status.PROCESSING]).update(
            status=Order.Status.SHIPPED
        )
        self.message_user(request, f"{updated} order(s) marked as shipped.")

    @admin.action(description="Mark selected orders as delivered")
    def mark_delivered(self, request, queryset) -> None:
        updated = queryset.filter(status=Order.Status.SHIPPED).update(status=Order.Status.DELIVERED)
        self.message_user(request, f"{updated} order(s) marked as delivered.")

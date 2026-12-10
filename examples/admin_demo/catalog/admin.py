from __future__ import annotations

from django.contrib import admin
from django.db.models import Avg, Sum

from django_lightning.admin_ui import charts

from .models import Category, Product, Tag


class StockLevelFilter(admin.SimpleListFilter):
    title = "stock level"
    parameter_name = "stock_level"

    def lookups(self, request, model_admin):
        return (
            ("out", "Out of stock"),
            ("low", "Low (1–15)"),
            ("healthy", "In stock (16+)"),
        )

    def queryset(self, request, queryset):
        if self.value() == "out":
            return queryset.filter(stock_quantity=0)
        if self.value() == "low":
            return queryset.filter(stock_quantity__gte=1, stock_quantity__lte=15)
        if self.value() == "healthy":
            return queryset.filter(stock_quantity__gt=15)
        return queryset


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "parent", "display_order", "is_featured")
    list_filter = ("is_featured", "parent")
    list_editable = ("display_order", "is_featured")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    list_select_related = ("parent",)


@admin.register(Tag)
class TagAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = (
        "sku",
        "name",
        "category",
        "status",
        "price",
        "stock_quantity",
        "is_featured",
    )
    list_display_links = ("sku", "name")
    list_filter = ("status", "category", StockLevelFilter, "is_featured")
    list_editable = ("price", "stock_quantity", "is_featured")
    list_select_related = ("category",)
    search_fields = ("sku", "name", "description", "category__name")
    search_help_text = "Search by SKU, product name, description, or category."
    date_hierarchy = "launch_date"
    prepopulated_fields = {"slug": ("name",)}
    filter_horizontal = ("tags",)
    radio_fields = {"fulfillment_type": admin.HORIZONTAL}
    readonly_fields = ("created_at", "updated_at")
    actions = ("mark_featured", "mark_active")

    fieldsets = (
        (
            "Product details",
            {
                "fields": (
                    ("sku", "status"),
                    "name",
                    "slug",
                    "category",
                    "description",
                ),
            },
        ),
        (
            "Pricing & inventory",
            {
                "description": "Retail pricing, unit cost, and current warehouse availability.",
                "fields": (
                    ("price", "cost"),
                    ("stock_quantity", "rating"),
                    "fulfillment_type",
                    "launch_date",
                    "is_featured",
                ),
            },
        ),
        (
            "Merchandising",
            {
                "fields": ("tags",),
            },
        ),
        (
            "Metadata & audit",
            {
                "classes": ("collapse",),
                "fields": ("metadata", ("created_at", "updated_at")),
            },
        ),
    )

    lightning_charts = (
        charts.Breakdown("category", title="Products by category"),
        charts.Breakdown("status", title="Products by status"),
        charts.Breakdown("category", aggregate=Sum("stock_quantity"), title="Units in stock"),
        charts.Breakdown("category", aggregate=Avg("rating"), title="Average rating"),
    )

    @admin.action(description="Mark selected products as featured")
    def mark_featured(self, request, queryset) -> None:
        updated = queryset.update(is_featured=True)
        self.message_user(request, f"{updated} product(s) marked as featured.")

    @admin.action(description="Publish selected products as active")
    def mark_active(self, request, queryset) -> None:
        updated = queryset.update(status=Product.Status.ACTIVE)
        self.message_user(request, f"{updated} product(s) set to active.")

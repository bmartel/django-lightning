"""Admin configuration for the test models, exercising most ModelAdmin options."""

from django.contrib import admin
from django.db.models import Sum
from django.http import HttpResponse
from django.utils.html import format_html

from django_lightning.admin_ui import charts
from tests.sampleapp.models import Category, Label, Product, Ticket


def stock_gauge(queryset):
    """A raw ECharts option: the escape hatch for any chart type."""
    total = queryset.aggregate(total=Sum("quantity"))["total"] or 0
    hidden = {"show": False}
    return {
        "series": [
            {
                "type": "gauge",
                "startAngle": 90,
                "endAngle": -270,
                "max": 5000,
                "radius": "88%",
                "progress": {"show": True, "width": 14, "roundCap": True},
                "axisLine": {"lineStyle": {"width": 14}},
                "pointer": hidden,
                "axisTick": hidden,
                "splitLine": hidden,
                "axisLabel": hidden,
                "title": hidden,
                "detail": {"offsetCenter": [0, 0], "fontSize": 26, "color": "inherit"},
                "data": [{"value": total, "name": "Units"}],
            }
        ]
    }


class ProductInline(admin.TabularInline):
    model = Product
    extra = 1
    fields = ("name", "status", "price", "created_at")


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "product_count")
    search_fields = ("name",)
    inlines = (ProductInline,)

    @admin.display(description="Products")
    def product_count(self, obj):
        return obj.products.count()


@admin.register(Product)
class ProductAdmin(admin.ModelAdmin):
    list_display = ("name", "category", "status", "price", "quantity", "is_active", "badge")
    list_filter = ("status", "is_active", "category")
    list_editable = ("quantity",)
    search_fields = ("name", "description")
    date_hierarchy = "created_at"
    autocomplete_fields = ("category",)
    readonly_fields = ("public_id", "views")
    exclude = ("thumbnail", "api_token")
    actions = ("make_live", "export_names")
    lightning_charts = (
        charts.TimeSeries("created_at", title="Products added", period="month", dashboard=True),
        charts.Breakdown("status"),
        charts.Breakdown("category", limit=3),
        charts.TimeSeries(
            "created_at",
            title="Units added",
            aggregate=Sum("quantity"),
            period="month",
            kind="column",
        ),
        charts.ECharts("Stock gauge", lambda request, queryset: stock_gauge(queryset)),
    )
    fieldsets = (
        (None, {"fields": ("name", ("status", "is_active"), "category", "description")}),
        ("Stock", {"fields": ("price", "weight", "quantity", "views")}),
        (
            "Details",
            {
                "classes": ("collapse",),
                "description": "Scheduling and metadata",
                "fields": (
                    "released_on",
                    "available_from",
                    "created_at",
                    "attributes",
                    "origin_ip",
                    "public_id",
                ),
            },
        ),
    )

    @admin.display(description="Badge")
    def badge(self, obj):
        return format_html("<b>{}</b>", obj.status.upper())

    @admin.action(description="Mark selected products live", permissions=["change"])
    def make_live(self, request, queryset):
        updated = queryset.update(status=Product.Status.LIVE)
        self.message_user(request, f"{updated} product(s) marked live.")

    @admin.action(description="Export names", permissions=["view"])
    def export_names(self, request, queryset):
        body = "\n".join(queryset.order_by("name").values_list("name", flat=True))
        response = HttpResponse(body, content_type="text/plain")
        response["Content-Disposition"] = 'attachment; filename="names.txt"'
        return response


@admin.register(Ticket)
class TicketAdmin(admin.ModelAdmin):
    list_display = ("title", "type")
    # Keeps the stock pages: the opt-out the interface honours per ModelAdmin.
    lightning_admin = False


@admin.register(Label)
class LabelAdmin(admin.ModelAdmin):
    list_display = ("code", "text")
    search_fields = ("code", "text")

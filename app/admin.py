from django.contrib import admin
from django.contrib.auth.admin import UserAdmin as BaseUserAdmin

from app.models import APIKey, Tenant, TenantMember, User
from django_lightning.admin_ui import charts


@admin.register(User)
class UserAdmin(BaseUserAdmin):
    list_display = (
        "username",
        "email",
        "first_name",
        "last_name",
        "is_staff",
        "is_active",
        "created_at",
    )
    list_filter = ("is_staff", "is_superuser", "is_active", "date_joined")
    search_fields = ("username", "email", "first_name", "last_name")
    ordering = ("-date_joined",)
    # Shown in the list page's Insights panel; the first one is also pinned to
    # the admin home page.
    lightning_charts = (
        charts.TimeSeries("date_joined", title="Sign-ups", dashboard=True),
        charts.TimeSeries("date_joined", title="Sign-ups by month", period="month", kind="column"),
        charts.Breakdown("is_active", title="Active accounts"),
    )

    fieldsets = tuple(BaseUserAdmin.fieldsets or ()) + (
        ("Profile Information", {"fields": ("bio", "avatar_url")}),
    )
    add_fieldsets = tuple(BaseUserAdmin.add_fieldsets or ()) + (
        ("Profile Information", {"fields": ("bio", "avatar_url")}),
    )


class TenantMemberInline(admin.TabularInline):
    model = TenantMember
    extra = 0
    autocomplete_fields = ("user",)


@admin.register(Tenant)
class TenantAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "created_at")
    search_fields = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    inlines = (TenantMemberInline,)


@admin.register(APIKey)
class APIKeyAdmin(admin.ModelAdmin):
    """Keys are created through ``app.auth.create_api_key`` (the raw key is shown once).

    The admin can review, deactivate and expire keys but never displays or edits
    the stored hash.
    """

    list_display = ("name", "prefix", "user", "is_active", "expires_at", "created_at")
    list_filter = ("is_active",)
    search_fields = ("name", "prefix", "user__username")
    list_select_related = ("user",)
    autocomplete_fields = ("user",)
    readonly_fields = ("prefix", "created_at")
    exclude = ("key_hash",)

    def has_add_permission(self, request) -> bool:
        return False

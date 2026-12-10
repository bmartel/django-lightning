"""URL configuration for the Lightning Admin demo project."""

from django.contrib import admin
from django.urls import include, path
from django.views.generic import RedirectView

from django_lightning import admin_ui

admin.site.site_header = "Meridian Commerce"
admin.site.site_title = "Meridian Admin"
admin.site.index_title = "Operations overview"
admin.site.site_url = None

urlpatterns = [
    path("", RedirectView.as_view(url="/admin/", permanent=False)),
    path("admin/", admin_ui.site.urls),
    path("", include("django_bolt.urls")),
]

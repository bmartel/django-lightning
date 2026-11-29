from django.urls import include, path

from django_lightning import admin_ui

urlpatterns = [
    # Lightning Admin presents the ModelAdmin classes registered with
    # django.contrib.admin. To go back to the stock pages use `admin.site.urls`.
    path("admin/", admin_ui.site.urls),
    path("", include("django_bolt.urls")),
]

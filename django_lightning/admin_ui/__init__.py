"""Lightning Admin: a Material Design 3 interface for the Django admin.

It replaces the pages of ``django.contrib.admin`` and keeps everything behind
them. Your ``ModelAdmin`` classes, permissions, forms, validation, actions,
filters, inlines and log entries are used as they are; only the HTML is new. The
interface is a single-page app written with the Alacris web components
(``@alacris/core`` signals, ``@alacris/ui`` Material components), shipped as
static files of this package: no Node toolchain, no CDN, no inline scripts.

Switch it on by changing one line of the URL configuration::

    from django_lightning import admin_ui

    urlpatterns = [
        path("admin/", admin_ui.site.urls),   # was: admin.site.urls
    ]

``admin_ui.site`` wraps ``django.contrib.admin.site``. For a custom ``AdminSite``
use ``admin_ui.LightningAdmin(my_site).urls``.

Charts (Apache ECharts) are declared on a ``ModelAdmin`` with
``lightning_charts``; see :mod:`django_lightning.admin_ui.charts`.

The URLs and their names do not change (``reverse("admin:app_model_change")``
still works), and anything this interface does not cover (custom admin views, a
``ModelAdmin`` with ``lightning_admin = False``) is served by the stock admin at
the same address.
"""

from django_lightning.admin_ui.site import LightningAdmin, site

__all__ = ["LightningAdmin", "site"]

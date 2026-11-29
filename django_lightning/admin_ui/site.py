"""URL routing for Lightning Admin.

``LightningAdmin`` wraps an existing ``AdminSite``. It serves the single-page
shell for the standard admin pages, mounts the JSON API the shell talks to, and
passes every other request to the wrapped site's own views.
"""

from __future__ import annotations

import json
from collections.abc import Callable
from pathlib import Path
from typing import Any

from django.contrib.auth.decorators import login_not_required
from django.contrib.auth.views import redirect_to_login
from django.core.exceptions import ImproperlyConfigured
from django.http import HttpRequest, HttpResponse, HttpResponseRedirect
from django.shortcuts import render
from django.urls import URLPattern, URLResolver, path, reverse
from django.urls.resolvers import RoutePattern
from django.utils.translation import get_language, get_language_bidi
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import ensure_csrf_cookie

from django_lightning.conf import get_setting

API_PREFIX = "-/api/"


class LightningAdmin:
    """Serve the Lightning Admin interface for ``admin_site``.

    ``admin_site`` defaults to ``django.contrib.admin.site``. The instance keeps
    no registry of its own: models are registered on the wrapped site as usual.
    """

    def __init__(self, admin_site: Any = None) -> None:
        self._admin_site = admin_site

    @property
    def admin_site(self) -> Any:
        if self._admin_site is None:
            from django.apps import apps
            from django.contrib import admin

            if not apps.is_installed("django.contrib.admin"):
                raise ImproperlyConfigured(
                    "Lightning Admin needs 'django.contrib.admin' in INSTALLED_APPS: "
                    "it presents the ModelAdmin classes registered there."
                )
            self._admin_site = admin.site
        return self._admin_site

    # ------------------------------------------------------------------ #
    # Which models the single-page interface handles
    # ------------------------------------------------------------------ #
    def is_classic(self, model_admin: Any) -> bool:
        """Whether a ModelAdmin keeps the stock pages (opt-out)."""
        if getattr(model_admin, "lightning_admin", True) is False:
            return True
        opts = model_admin.opts
        label = f"{opts.app_label}.{opts.model_name}"
        return label in {str(item).lower() for item in get_setting("ADMIN_CLASSIC_MODELS")}

    def model_admin_for(self, app_label: str, model_name: str) -> Any | None:
        for model, model_admin in self.admin_site._registry.items():
            if model._meta.app_label == app_label and model._meta.model_name == model_name:
                return model_admin
        return None

    # ------------------------------------------------------------------ #
    # URLs
    # ------------------------------------------------------------------ #
    @property
    def urls(self) -> tuple[list[URLPattern | URLResolver], str, str]:
        return self.get_urls(), "admin", self.admin_site.name

    def get_urls(self) -> list[URLPattern | URLResolver]:
        from django_lightning.admin_ui import api

        site = self.admin_site
        stock = site.get_urls()
        # Resolves a path below the admin root against the stock URL table, for
        # requests the shell does not answer (form posts from stock pages).
        stock_resolver = URLResolver(RoutePattern(""), stock)

        def shell(kind: str) -> Callable[..., HttpResponse]:
            return self._shell_view(kind, stock_resolver)

        patterns: list[URLPattern | URLResolver] = [
            path(API_PREFIX, api.build_urls(self)),
            # The names repeat the stock ones on purpose: `resolve()` then reports
            # the same URL name the stock admin would, which its "preserved
            # filters" logic compares against.
            path("", shell("page"), name="index"),
            path("password_change/", shell("page"), name="password_change"),
        ]
        if not get_setting("ADMIN_CLASSIC_LOGIN"):
            patterns.append(path("login/", shell("login"), name="login"))
        app_labels: list[str] = []
        for model, model_admin in site._registry.items():
            opts = model._meta
            if opts.app_label not in app_labels:
                app_labels.append(opts.app_label)
            if self.is_classic(model_admin):
                continue
            base = f"{opts.app_label}/{opts.model_name}/"
            name = f"{opts.app_label}_{opts.model_name}"
            patterns += [
                path(base, shell("page"), name=f"{name}_changelist"),
                path(f"{base}add/", shell("page"), name=f"{name}_add"),
                path(f"{base}<path:object_id>/change/", shell("page"), name=f"{name}_change"),
                path(f"{base}<path:object_id>/delete/", shell("page"), name=f"{name}_delete"),
                path(f"{base}<path:object_id>/history/", shell("page"), name=f"{name}_history"),
            ]
            if hasattr(model_admin, "user_change_password"):
                patterns.append(path(f"{base}<path:object_id>/password/", shell("page")))
        patterns += [path(f"{label}/", shell("page")) for label in app_labels]
        # The stock table follows: it carries the URL names (``admin:index``,
        # ``admin:app_model_change``, …) and serves everything not listed above.
        return patterns + stock

    def _shell_view(self, kind: str, stock_resolver: URLResolver) -> Callable[..., HttpResponse]:
        site = self.admin_site

        @never_cache
        @ensure_csrf_cookie
        @login_not_required
        def view(request: HttpRequest, **kwargs: Any) -> HttpResponse:
            root = reverse("admin:index", current_app=site.name)
            if request.method not in ("GET", "HEAD"):
                # A stock page (an action's confirmation step, a custom view's
                # form) posted to this address: the stock view handles it.
                match = stock_resolver.resolve(request.path[len(root) :])
                request.resolver_match = match
                return match.func(request, *match.args, **match.kwargs)
            allowed = site.has_permission(request)
            if kind == "login":
                if allowed:
                    return HttpResponseRedirect(_safe_next(request, root) or root)
            elif not allowed:
                return redirect_to_login(
                    request.get_full_path(), reverse("admin:login", current_app=site.name)
                )
            request.current_app = site.name
            return self.render_shell(request)

        view.admin_site = site  # type: ignore[attr-defined]
        return view

    def render_shell(self, request: HttpRequest) -> HttpResponse:
        from django_lightning.admin_ui import api

        payload = api.session_payload(self, request)
        return render(
            request,
            "lightning_admin/shell.html",
            {
                "bootstrap": _script_safe_json(payload),
                "site_title": payload["site"]["title"],
                "lang": get_language() or "en",
                "dir": "rtl" if get_language_bidi() else "ltr",
                "modules": MODULES,
            },
        )


def _safe_next(request: HttpRequest, root: str) -> str | None:
    """The ``next`` parameter, only when it points inside this admin."""
    target = request.GET.get("next", "")
    if target.startswith(root) and "//" not in target and "\\" not in target:
        return target
    return None


def _script_safe_json(value: Any) -> str:
    """JSON for a ``<script type="application/json">`` block.

    ``<``, ``>`` and ``&`` are written as escapes so no value can close the
    element or open a comment, whatever it contains.
    """
    text = json.dumps(value, ensure_ascii=False, separators=(",", ":"))
    return (
        text.replace("<", "\\u003C")
        .replace(">", "\\u003E")
        .replace("&", "\\u0026")
        .replace(" ", "\\u2028")
        .replace(" ", "\\u2029")
    )


def _modules() -> tuple[str, ...]:
    """Every JavaScript module of the interface, relative to the static root.

    The shell preloads them so the browser fetches them in parallel instead of
    discovering them one import at a time. The list is read from the package,
    so a vendored upgrade (new chunk names) needs no change here.
    """
    static_root = Path(__file__).resolve().parent.parent / "static"
    base = static_root / "lightning_admin"
    folders = (
        base / "vendor" / "alacris" / "core",
        base / "vendor" / "alacris" / "ui",
        base / "app",
    )
    found: list[str] = []
    for folder in folders:
        found += sorted(
            path.relative_to(static_root).as_posix()
            for path in folder.rglob("*.js")
            if path.name
            not in ("main.js", "store.js", "context.js", "motion.js", "tokens.js", "theme.js")
        )
    return tuple(found)


MODULES = _modules()

site = LightningAdmin()

"""The JSON API behind Lightning Admin.

Every endpoint calls the ``ModelAdmin`` (or ``AdminSite``) view the stock admin
would have called, with the same request data, and reports what that view
decided. A stock view answers with a redirect (success), a template response
(a page to show: a form with errors, a confirmation) or an exception (permission
denied, not found); those become ``{"ok": true, "redirect": ...}``, a JSON
description of the page, or a JSON error.

Authorization is therefore exactly the admin's: ``AdminSite.has_permission``
guards every endpoint here, and each ``ModelAdmin`` view applies its own
``has_*_permission`` and ``get_queryset`` before anything is read or written.
Requests are authenticated by the session cookie and state-changing ones carry
the CSRF token, as the stock admin's forms do.
"""

from __future__ import annotations

import html
from collections.abc import Callable
from functools import wraps
from typing import Any

from django.contrib import messages
from django.contrib.admin.models import LogEntry
from django.contrib.admin.options import IncorrectLookupParameters
from django.contrib.admin.utils import quote, unquote
from django.contrib.auth import logout as auth_logout
from django.contrib.auth.decorators import login_not_required
from django.core.exceptions import PermissionDenied, SuspiciousOperation
from django.core.serializers.json import DjangoJSONEncoder
from django.http import Http404, HttpRequest, HttpResponse, HttpResponseRedirect, JsonResponse
from django.middleware.csrf import get_token
from django.templatetags.static import static
from django.urls import URLPattern, URLResolver, include, path, resolve, reverse
from django.utils.html import strip_tags
from django.utils.safestring import SafeData
from django.utils.text import capfirst
from django.utils.translation import get_language, get_language_bidi
from django.utils.translation import gettext as _
from django.views.decorators.cache import never_cache
from django.views.decorators.csrf import csrf_protect
from django.views.decorators.debug import sensitive_post_parameters

import django_lightning
from django_lightning.admin_ui import caching, charts, schema
from django_lightning.conf import get_setting
from django_lightning.models import AdminSettings

View = Callable[..., HttpResponse]

# Most models searched by one global search request, and rows shown per model.
SEARCH_MODELS = 12
SEARCH_ROWS = 5
# Bounds of the home page: counted models, pinned charts, recent actions.
DASHBOARD_COUNTS = 24
DASHBOARD_CHARTS = 6
RECENT_ACTIONS = 5


def _json(data: Any, status: int = 200) -> JsonResponse:
    return JsonResponse(data, status=status, encoder=DjangoJSONEncoder, safe=False)


def _error(status: int, code: str, detail: str = "", **extra: Any) -> JsonResponse:
    return _json({"error": code, "detail": detail, **extra}, status)


def _messages(request: HttpRequest) -> list[dict[str, str]]:
    """Messages queued by ``message_user`` during this request (consumed)."""
    out = []
    for message in messages.get_messages(request):
        text = message.message
        if isinstance(text, SafeData):
            # The admin links the object in its success messages. Messages are
            # shown as plain text here, so the markup is dropped.
            text = html.unescape(strip_tags(str(text)))
        out.append({"level": message.level_tag or "info", "text": str(text)})
    return out


def _context(response: HttpResponse) -> dict[str, Any] | None:
    return getattr(response, "context_data", None)


def _passthrough(response: HttpResponse) -> HttpResponse:
    """A stock response this API has no JSON form for (a download, a custom page).

    The interface shows it as it is: a file is saved, an HTML page replaces the
    document and continues with the stock admin.
    """
    response["X-Lightning-Passthrough"] = "1"
    return response


# --------------------------------------------------------------------------- #
# Endpoint decorators
# --------------------------------------------------------------------------- #
def endpoint(
    la: Any, methods: tuple[str, ...] = ("GET",), public: bool = False
) -> Callable[[View], View]:
    """Method check, staff check and JSON errors for one API view."""

    def decorator(fn: View) -> View:
        @wraps(fn)
        def view(request: HttpRequest, *args: Any, **kwargs: Any) -> HttpResponse:
            site = la.admin_site
            if request.method not in methods:
                return _error(405, "method_not_allowed")
            if not public and not site.has_permission(request):
                return _error(
                    401, "auth", _("Please log in again, because your session has expired.")
                )
            request.current_app = site.name
            try:
                return fn(request, *args, **kwargs)
            except PermissionDenied:
                return _error(403, "forbidden", _("You don’t have permission to do that."))
            except Http404:
                return _error(404, "not_found", _("Not found."))
            except SuspiciousOperation:
                return _error(400, "bad_request", _("That request was not valid."))

        # The view answers unauthenticated requests itself (401 as JSON), so
        # LoginRequiredMiddleware must not turn them into redirects.
        return never_cache(csrf_protect(login_not_required(view)))

    return decorator


def model_endpoint(la: Any, methods: tuple[str, ...] = ("GET",)) -> Callable[[View], View]:
    """An endpoint for one registered model: resolves its ``ModelAdmin``."""

    def decorator(fn: View) -> View:
        @endpoint(la, methods)
        @wraps(fn)
        def view(
            request: HttpRequest, app_label: str, model_name: str, **kwargs: Any
        ) -> HttpResponse:
            model_admin = la.model_admin_for(app_label, model_name)
            if model_admin is None or la.is_classic(model_admin):
                raise Http404
            return fn(request, model_admin, **kwargs)

        return view

    return decorator


def _as_stock(request: HttpRequest, la: Any, name: str, *args: Any) -> None:
    """Make ``request`` look like one for the stock admin URL ``name``.

    The stock views build redirects and "preserved filters" from the request
    path, so they must see their own address, not this API's.
    """
    url = reverse(f"admin:{name}", args=args, current_app=la.admin_site.name)
    script = request.META.get("SCRIPT_NAME", "")
    request.path = url
    request.path_info = url[len(script) :] if script and url.startswith(script) else url
    request.resolver_match = resolve(request.path_info)


# --------------------------------------------------------------------------- #
# Session
# --------------------------------------------------------------------------- #
def session_payload(la: Any, request: HttpRequest) -> dict[str, Any]:
    """Everything the interface needs to start: who, what they may see, where."""
    site = la.admin_site
    root = reverse("admin:index", current_app=site.name)
    user = request.user
    allowed = site.has_permission(request)
    script_name = request.META.get("SCRIPT_NAME", "")
    site_url = site.site_url
    if site_url == "/" and script_name:
        site_url = script_name
    return {
        "site": {
            "title": str(site.site_title),
            "header": str(site.site_header),
            "index_title": str(site.index_title),
            "site_url": site_url,
            "root": root,
            "api": root + "-/api/",
            "static": static("lightning_admin/"),
            "version": django_lightning.__version__,
        },
        "csrf": get_token(request),
        "user": (
            {
                "username": user.get_username(),
                "name": (getattr(user, "get_short_name", lambda: "")() or user.get_username()),
                "full_name": getattr(user, "get_full_name", lambda: "")() or user.get_username(),
                "can_change_password": user.has_usable_password(),
            }
            if user.is_authenticated
            else None
        ),
        "allowed": allowed,
        "apps": schema.app_list(la, request, site.get_app_list(request)) if allowed else [],
        "theme": dict(get_setting("ADMIN_THEME") or {}),
        "lang": get_language() or "en",
        "dir": "rtl" if get_language_bidi() else "ltr",
        "strings": _strings(),
    }


def _strings() -> dict[str, str]:
    """Interface text, taken from Django's own translation catalogs.

    Every message here already exists in ``django.contrib.admin`` (or auth), so
    the interface follows ``LANGUAGE_CODE`` without shipping translations.
    """
    return {
        "add": _("Add"),
        "add_another": _("Add another %(verbose_name)s"),
        "add_name": _("Add %(name)s"),
        "all": _("All"),
        "change": _("Change"),
        "change_password": _("Change password"),
        "clear_filters": _("Clear all filters"),
        "close": _("Close"),
        "delete": _("Delete"),
        "filter": _("Filter"),
        "go": _("Go"),
        "history": _("History"),
        "home": _("Home"),
        "log_in": _("Log in"),
        "log_out": _("Log out"),
        "no": _("No"),
        "yes": _("Yes"),
        "none": _("None"),
        "unknown": _("Unknown"),
        "recent_actions": _("Recent actions"),
        "none_available": _("None available"),
        "save": _("Save"),
        "save_add_another": _("Save and add another"),
        "save_as_new": _("Save as new"),
        "save_continue": _("Save and continue editing"),
        "search": _("Search"),
        "show_all": _("Show all"),
        "site_administration": _("Site administration"),
        "view": _("View"),
        "view_on_site": _("View on site"),
        "view_site": _("View site"),
        "confirm_yes": _("Yes, I’m sure"),
        "confirm_no": _("No, take me back"),
        "are_you_sure": _("Are you sure?"),
        "currently": _("Currently"),
        "clear": _("Clear"),
        "today": _("Today"),
        "now": _("Now"),
        "remove": _("Remove"),
        "action": _("Action:"),
        "no_permission": _("You don’t have permission to view or edit anything."),
        "fix_errors": _("Please correct the errors below."),
        "fix_error": _("Please correct the error below."),
        "date_time": _("Date/time"),
        "time": _("Time:").rstrip(" :\u00a0"),
        "date": _("Date:").rstrip(" :\u00a0"),
        "not_authorized": _(
            "You are authenticated as %(username)s, but are not authorized to access this "
            "page. Would you like to login to a different account?"
        ),
        "delete_confirm": _(
            "Are you sure you want to delete the %(object_name)s “%(escaped_object)s”? All "
            "of the following related items will be deleted:"
        ),
        "delete_selected_confirm": _(
            "Are you sure you want to delete the selected %(objects_name)s? All of the "
            "following objects and their related items will be deleted:"
        ),
        "delete_perms_lacking": _(
            "Deleting the %(object_name)s '%(escaped_object)s' would result in deleting "
            "related objects, but your account doesn't have permission to delete the "
            "following types of objects:"
        ),
        "delete_protected": _(
            "Deleting the %(object_name)s '%(escaped_object)s' would require deleting the "
            "following protected related objects:"
        ),
        "summary": _("Summary"),
        "objects": _("Objects"),
        "selected_count": _("%(sel)s of %(cnt)s selected"),
        "select_all": _("Select all %(total_count)s %(module_name)s"),
        "clear_selection": _("Clear selection"),
        "results": _("results"),
        "total": _("total"),
        "add_row": _("Add another %(verbose_name)s"),
        "password": _("Password"),
        "models_in_app": _("Models in the %(name)s application"),
        "my_actions": _("My actions"),
        "action_add": _("Added"),
        "action_change": _("Changed"),
        "action_delete": _("Deleted"),
        "welcome": _("Welcome,"),
        "loading": _("Loading…"),
        "other": _("Other"),
        "show_counts": _("Show counts"),
        "settings": _("Settings"),
        "user": _("User"),
        "no_history": _(
            "This object doesn’t have a change history. It probably wasn’t added via this "
            "admin site."
        ),
    }


# --------------------------------------------------------------------------- #
# URL table
# --------------------------------------------------------------------------- #
def build_urls(la: Any) -> Any:
    site = la.admin_site
    api = _Api(la)
    patterns: list[URLPattern | URLResolver] = [
        path("session/", api.session),
        path("login/", api.login),
        path("logout/", api.logout),
        path("password-change/", api.password_change),
        path("index/", api.index),
        path("search/", api.search),
        path("m/<str:app_label>/<str:model_name>/", api.changelist),
        path("m/<str:app_label>/<str:model_name>/charts/", api.model_charts),
        path("m/<str:app_label>/<str:model_name>/add/", api.changeform),
        path("m/<str:app_label>/<str:model_name>/<path:object_id>/change/", api.changeform),
        path("m/<str:app_label>/<str:model_name>/<path:object_id>/delete/", api.delete),
        path("m/<str:app_label>/<str:model_name>/<path:object_id>/history/", api.history),
        path("m/<str:app_label>/<str:model_name>/<path:object_id>/password/", api.user_password),
    ]
    del site
    return include(patterns)


class _Api:
    """The endpoints of one ``LightningAdmin``."""

    def __init__(self, la: Any) -> None:
        self.la = la
        site = la.admin_site

        # -- session ---------------------------------------------------------
        @endpoint(la, ("GET",), public=True)
        def session(request: HttpRequest) -> HttpResponse:
            return _json(session_payload(la, request))

        @sensitive_post_parameters()
        @endpoint(la, ("GET", "POST"), public=True)
        def login(request: HttpRequest) -> HttpResponse:
            _as_stock(request, la, "login")
            if request.method == "GET" and site.has_permission(request):
                return _json({"ok": True, "session": session_payload(la, request)})
            response = site.login(request)
            if isinstance(response, HttpResponseRedirect):
                # The stock view logged the user in. Staff-only access is the
                # login form's own rule (AdminAuthenticationForm).
                return _json({"ok": True, "session": session_payload(la, request)})
            form = (_context(response) or {}).get("form")
            if form is None:
                return _passthrough(response)
            if request.method == "POST":
                return _json({"errors": schema.simple_form_errors(form)}, 422)
            return _json({"form": schema.simple_form(form, la, request)})

        @endpoint(la, ("POST",), public=True)
        def logout(request: HttpRequest) -> HttpResponse:
            auth_logout(request)
            return _json({"ok": True, "session": session_payload(la, request)})

        @sensitive_post_parameters()
        @endpoint(la, ("GET", "POST"))
        def password_change(request: HttpRequest) -> HttpResponse:
            _as_stock(request, la, "password_change")
            response = site.password_change(request)
            if isinstance(response, HttpResponseRedirect):
                return _json(
                    {
                        "ok": True,
                        "redirect": reverse("admin:index", current_app=site.name),
                        "messages": [{"level": "success", "text": _("Your password was changed.")}],
                        "csrf": get_token(request),
                    }
                )
            form = (_context(response) or {}).get("form")
            if form is None:
                return _passthrough(response)
            if request.method == "POST":
                return _json({"errors": schema.simple_form_errors(form)}, 422)
            return _json(
                {"title": _("Password change"), "form": schema.simple_form(form, la, request)}
            )

        # -- overview --------------------------------------------------------
        @endpoint(la)
        def index(request: HttpRequest) -> HttpResponse:
            """The home page: counts, activity, pinned charts, recent actions."""
            # `endpoint` has established that this is an authenticated staff user.
            user: Any = request.user

            def overview() -> dict[str, Any]:
                counts: dict[str, int | None] = {}
                pinned: list[dict[str, Any]] = []
                for model, model_admin in site._registry.items():
                    if la.is_classic(model_admin):
                        continue
                    if not model_admin.has_view_or_change_permission(request):
                        continue
                    opts = model._meta
                    label = f"{opts.app_label}/{opts.model_name}"
                    queryset = model_admin.get_queryset(request)
                    # `show_full_result_count = False` is how an admin says "this
                    # table is too large to count"; honour it here as well.
                    countable = (
                        model_admin.show_full_result_count
                        and getattr(model_admin, "lightning_singleton_pk", None) is None
                    )
                    if countable and len(counts) < DASHBOARD_COUNTS:
                        counts[label] = queryset.count()
                    for index, chart in enumerate(charts.charts_for(model_admin, request)):
                        if chart.dashboard and len(pinned) < DASHBOARD_CHARTS:
                            data = chart.describe(request, queryset, f"{label}:{index}")
                            data["url"] = reverse(
                                f"admin:{opts.app_label}_{opts.model_name}_changelist",
                                current_app=site.name,
                            )
                            pinned.append(data)
                return {"counts": counts, "activity": charts.activity(request), "charts": pinned}

            data = caching.cached(
                request,
                site.name,
                "home",
                AdminSettings.load().dashboard_cache_seconds,
                overview,
                refresh="refresh" in request.GET,
            )
            # The user's own latest actions are one indexed query: always current.
            entries = LogEntry.objects.filter(user=user).select_related("content_type", "user")[
                :RECENT_ACTIONS
            ]
            data["recent"] = schema.log_entries(entries)
            return _json(data)

        @endpoint(la)
        def search(request: HttpRequest) -> HttpResponse:
            query = request.GET.get("q", "").strip()[:100]
            groups: list[dict[str, Any]] = []
            if len(query) < 2:
                return _json({"groups": groups})
            searched = 0
            for model, model_admin in site._registry.items():
                if searched >= SEARCH_MODELS:
                    break
                if not model_admin.search_fields or la.is_classic(model_admin):
                    continue
                if not model_admin.has_view_or_change_permission(request):
                    continue
                searched += 1
                queryset = model_admin.get_queryset(request)
                queryset, may_have_duplicates = model_admin.get_search_results(
                    request, queryset, query
                )
                if may_have_duplicates:
                    queryset = queryset.distinct()
                opts = model._meta
                results = [
                    {
                        "label": str(obj),
                        "url": reverse(
                            f"admin:{opts.app_label}_{opts.model_name}_change",
                            args=(quote(obj.pk),),
                            current_app=site.name,
                        ),
                    }
                    for obj in queryset[:SEARCH_ROWS]
                ]
                if results:
                    groups.append(
                        {
                            "name": str(capfirst(opts.verbose_name_plural)),
                            "url": reverse(
                                f"admin:{opts.app_label}_{opts.model_name}_changelist",
                                current_app=site.name,
                            ),
                            "results": results,
                        }
                    )
            return _json({"groups": groups})

        # -- models ----------------------------------------------------------
        @model_endpoint(la, ("GET", "POST"))
        def changelist(request: HttpRequest, model_admin: Any) -> HttpResponse:
            opts = model_admin.opts
            _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_changelist")
            response = model_admin.changelist_view(request)
            ctx = _context(response)
            if request.method == "POST":
                # An action or an inline edit may have changed rows: counts and
                # charts computed before it are no longer current.
                caching.invalidate()
                if isinstance(response, HttpResponseRedirect):
                    return _json({"ok": True, "messages": _messages(request)})
                if ctx and "deletable_objects" in ctx and "queryset" in ctx:
                    # The built-in "delete selected" action asks first.
                    return _json({"confirm": schema.delete_confirmation(ctx)})
                if ctx and "cl" in ctx:
                    formset = ctx["cl"].formset
                    errors = schema.formset_errors(formset) if formset is not None else None
                    return _json({"errors": errors, "messages": _messages(request)}, 422)
                return _passthrough(response)
            if isinstance(response, HttpResponseRedirect) or not ctx or "cl" not in ctx:
                # A filter or ordering parameter the changelist rejected.
                return _error(400, "invalid_lookup", _("Database error"))
            data = schema.changelist(ctx, model_admin, la, request)
            data["charts"] = len(charts.charts_for(model_admin, request))
            data["messages"] = _messages(request)
            return _json(data)

        @model_endpoint(la, ("GET", "POST"))
        def changeform(
            request: HttpRequest, model_admin: Any, object_id: str | None = None
        ) -> HttpResponse:
            opts = model_admin.opts
            if object_id is None:
                _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_add")
                response = model_admin.add_view(request)
            else:
                _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_change", object_id)
                response = model_admin.change_view(request, object_id)
            return self._form_response(request, response, model_admin)

        @model_endpoint(la, ("GET", "POST"))
        def user_password(request: HttpRequest, model_admin: Any, object_id: str) -> HttpResponse:
            view = getattr(model_admin, "user_change_password", None)
            if view is None:
                raise Http404
            request.path = request.path.replace("/-/api/m/", "/", 1)
            request.path_info = request.path_info.replace("/-/api/m/", "/", 1)
            response = view(request, unquote(object_id))
            return self._form_response(request, response, model_admin)

        @model_endpoint(la, ("GET", "POST"))
        def delete(request: HttpRequest, model_admin: Any, object_id: str) -> HttpResponse:
            opts = model_admin.opts
            _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_delete", object_id)
            response = model_admin.delete_view(request, object_id)
            if isinstance(response, HttpResponseRedirect):
                if request.method == "GET":
                    return _error(404, "not_found", messages=_messages(request))
                caching.invalidate()
                return _json({"ok": True, "redirect": response.url, "messages": _messages(request)})
            ctx = _context(response)
            if not ctx or "deleted_objects" not in ctx:
                return _passthrough(response)
            data = schema.delete_confirmation(ctx)
            # A POST that comes back as the page again was refused (protected
            # related objects).
            return _json(data, 409 if request.method == "POST" else 200)

        @model_endpoint(la)
        def model_charts(request: HttpRequest, model_admin: Any) -> HttpResponse:
            """Charts over the rows the list page shows for this query string."""
            if not model_admin.has_view_or_change_permission(request):
                raise PermissionDenied
            opts = model_admin.opts
            _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_changelist")
            try:
                changelist = model_admin.get_changelist_instance(request)
            except IncorrectLookupParameters:
                return _error(400, "invalid_lookup", _("Database error"))
            declared = charts.charts_for(model_admin, request)
            # One entry per filter-and-search combination; paging and sorting
            # do not change what the charts show.
            query = request.GET.copy()
            for name in ("p", "o", "refresh"):
                query.pop(name, None)
            scope = f"charts:{opts.label_lower}:{query.urlencode()}"
            return _json(
                caching.cached(
                    request,
                    site.name,
                    scope,
                    AdminSettings.load().charts_cache_seconds,
                    lambda: {"charts": charts.describe(declared, request, changelist.queryset)},
                    refresh="refresh" in request.GET,
                )
            )

        @model_endpoint(la)
        def history(request: HttpRequest, model_admin: Any, object_id: str) -> HttpResponse:
            opts = model_admin.opts
            _as_stock(request, la, f"{opts.app_label}_{opts.model_name}_history", object_id)
            response = model_admin.history_view(request, object_id)
            if isinstance(response, HttpResponseRedirect):
                return _error(404, "not_found", messages=_messages(request))
            ctx = _context(response)
            if not ctx or "action_list" not in ctx:
                return _passthrough(response)
            return _json(schema.history(ctx))

        self.session = session
        self.login = login
        self.logout = logout
        self.password_change = password_change
        self.index = index
        self.search = search
        self.changelist = changelist
        self.changeform = changeform
        self.user_password = user_password
        self.delete = delete
        self.history = history
        self.model_charts = model_charts

    def _form_response(
        self, request: HttpRequest, response: HttpResponse, model_admin: Any
    ) -> HttpResponse:
        la = self.la
        if isinstance(response, HttpResponseRedirect):
            if request.method == "GET":
                # The object does not exist (the stock view redirects with a message).
                return _error(404, "not_found", messages=_messages(request))
            caching.invalidate()
            return _json({"ok": True, "redirect": response.url, "messages": _messages(request)})
        ctx = _context(response)
        if ctx and "adminform" not in ctx and "adminForm" in ctx:
            # UserAdmin.user_change_password names it differently.
            ctx["adminform"] = ctx["adminForm"]
        if not ctx or "adminform" not in ctx:
            return _passthrough(response)
        if request.method == "POST":
            return _json({"errors": schema.form_errors(ctx), "messages": _messages(request)}, 422)
        ctx.setdefault("inline_admin_formsets", [])
        data = schema.changeform(ctx, model_admin, la, request)
        data["messages"] = _messages(request)
        return _json(data)

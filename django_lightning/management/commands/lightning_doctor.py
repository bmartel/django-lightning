"""Report how ready a Django project is to run on django-bolt with django-lightning.

Usage:
    python manage.py lightning_doctor
    python manage.py lightning_doctor --json
    python manage.py lightning_doctor --strict     # non-zero exit if anything fails

The command only reads configuration and metadata. It never connects to the
database, changes files or sends anything anywhere.
"""

from __future__ import annotations

import importlib.util
import inspect
import json
from dataclasses import asdict, dataclass
from typing import Any

import django
from django.apps import apps
from django.conf import settings
from django.core.management.base import BaseCommand, CommandError
from django.urls import URLPattern, URLResolver, get_resolver

from django_lightning.env import is_weak_secret_key
from django_lightning.native import _has_custom_conversion, is_native_available, native_version

OK, WARN, FAIL, INFO = "ok", "warn", "fail", "info"

# Servers that `manage.py runbolt` replaces. Having them installed is harmless;
# running the API through them is what forfeits the performance.
_REPLACED_SERVERS = ("gunicorn", "uvicorn", "daphne", "hypercorn", "granian", "uwsgi")
_PORTABLE_FRAMEWORKS = {
    "rest_framework": "Django REST Framework",
    "ninja": "Django Ninja",
    "fastapi": "FastAPI",
}
_NATIVE_VENDORS = ("postgresql", "sqlite")


@dataclass
class Finding:
    status: str
    area: str
    message: str
    action: str = ""


def _installed(module: str) -> bool:
    try:
        return importlib.util.find_spec(module) is not None
    except (ImportError, ValueError):
        return False


def _iter_patterns(patterns, prefix: str = ""):
    for pattern in patterns:
        if isinstance(pattern, URLResolver):
            yield from _iter_patterns(pattern.url_patterns, prefix + str(pattern.pattern))
        elif isinstance(pattern, URLPattern):
            yield prefix + str(pattern.pattern), pattern.callback


def _classify_view(callback: Any) -> str:
    view_class = getattr(callback, "view_class", None) or getattr(callback, "cls", None)
    module = getattr(view_class or callback, "__module__", "") or ""
    if module.startswith("django.contrib.admin"):
        return "admin"
    if view_class is not None:
        bases = {base.__module__.split(".")[0] for base in inspect.getmro(view_class)}
        if "rest_framework" in bases:
            return "drf"
        is_async = bool(getattr(view_class, "view_is_async", False))
        return "async" if is_async else "sync"
    target = inspect.unwrap(callback)
    return "async" if inspect.iscoroutinefunction(target) else "sync"


class Command(BaseCommand):
    help = "Check a project's readiness for django-bolt + django-lightning and list next steps."
    requires_system_checks: list[str] = []

    def add_arguments(self, parser):
        parser.add_argument("--json", action="store_true", help="Emit the report as JSON.")
        parser.add_argument(
            "--strict", action="store_true", help="Exit non-zero when any check fails."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        findings = [
            *self._check_platform(),
            *self._check_databases(),
            *self._check_models(),
            *self._check_urls(),
            *self._check_middleware(),
            *self._check_settings(),
        ]

        if options["json"]:
            self.stdout.write(json.dumps([asdict(finding) for finding in findings], indent=2))
        else:
            self._print(findings)

        failures = sum(1 for finding in findings if finding.status == FAIL)
        if failures and options["strict"]:
            raise CommandError(f"{failures} readiness check(s) failed.")

    # ------------------------------------------------------------------ #

    def _check_platform(self) -> list[Finding]:
        findings = []
        version = django.VERSION[:2]
        if version >= (6, 0):
            findings.append(Finding(OK, "platform", f"Django {django.get_version()}."))
        else:
            findings.append(
                Finding(
                    FAIL,
                    "platform",
                    f"Django {django.get_version()} is older than 6.0.",
                    "Upgrade Django first; django-lightning relies on the async ORM and "
                    "connection pooling of Django 6.",
                )
            )

        for app, hint in (
            ("django_bolt", "Add 'django_bolt' to INSTALLED_APPS."),
            ("django_lightning", "Add 'django_lightning' to INSTALLED_APPS and run migrate."),
        ):
            if apps.is_installed(app):
                findings.append(Finding(OK, "platform", f"'{app}' is in INSTALLED_APPS."))
            else:
                findings.append(Finding(FAIL, "platform", f"'{app}' is not installed.", hint))

        if is_native_available():
            findings.append(
                Finding(OK, "native", f"Native engine {native_version()} is importable.")
            )
        else:
            findings.append(
                Finding(
                    WARN,
                    "native",
                    "The native engine is not built; native helpers run through the ORM.",
                    "It is compiled from the Rust sources when the package is installed, "
                    "which needs a Rust toolchain. Projects set up with `--no-rust` do not "
                    "include those sources.",
                )
            )

        servers = [name for name in _REPLACED_SERVERS if _installed(name)]
        if servers:
            findings.append(
                Finding(
                    INFO,
                    "platform",
                    f"Installed app servers: {', '.join(servers)}.",
                    "Serve with `manage.py runbolt` instead; these can be removed once "
                    "nothing else uses them.",
                )
            )
        return findings

    def _check_databases(self) -> list[Finding]:
        findings = []
        for alias, config in settings.DATABASES.items():
            engine = config.get("ENGINE", "")
            vendor = next((v for v in _NATIVE_VENDORS if v in engine), None)
            if "postgis" in engine:
                vendor = "postgresql"
            name = str(config.get("NAME") or "")
            if vendor is None:
                findings.append(
                    Finding(
                        WARN,
                        "database",
                        f"'{alias}' uses {engine}: the native engine supports PostgreSQL and "
                        "SQLite.",
                        "Everything works through the ORM on this database; only the native "
                        "fast path is unavailable.",
                    )
                )
            elif vendor == "sqlite" and (name == ":memory:" or "mode=memory" in name):
                findings.append(
                    Finding(
                        INFO,
                        "database",
                        f"'{alias}' is an in-memory SQLite database; native reads fall back "
                        "to the ORM.",
                    )
                )
            else:
                findings.append(
                    Finding(OK, "database", f"'{alias}' ({vendor}) is supported natively.")
                )

            if vendor == "postgresql":
                pooled = bool((config.get("OPTIONS") or {}).get("pool"))
                max_age = config.get("CONN_MAX_AGE", 0)
                if not pooled and max_age != 0:
                    findings.append(
                        Finding(
                            WARN,
                            "database",
                            f"'{alias}' uses persistent connections without a pool.",
                            "Set OPTIONS['pool'] with CONN_MAX_AGE=0 (or front the database "
                            "with PgBouncer) so worker threads do not each hold a connection.",
                        )
                    )
        return findings

    def _check_models(self) -> list[Finding]:
        total = 0
        converting: list[str] = []
        composite: list[str] = []
        for model in apps.get_models():
            total += 1
            opts = model._meta
            if len(getattr(opts, "pk_fields", [opts.pk])) != 1:
                composite.append(opts.label)
            converting.extend(
                f"{opts.label}.{field.name}"
                for field in opts.concrete_fields
                if _has_custom_conversion(field)
            )

        findings = [Finding(OK, "models", f"{total} models inspected.")]
        if converting:
            shown = ", ".join(converting[:8]) + (" ..." if len(converting) > 8 else "")
            findings.append(
                Finding(
                    INFO,
                    "models",
                    f"{len(converting)} field(s) convert values in Python: {shown}.",
                    "Querysets selecting these columns are served by the ORM automatically "
                    "so the conversion still runs; no change needed.",
                )
            )
        if composite:
            findings.append(
                Finding(
                    INFO,
                    "models",
                    f"Composite primary keys: {', '.join(composite[:8])}.",
                    "register_native_collection needs a single-column key; use "
                    "native_json_response with your own ordering for these.",
                )
            )
        return findings

    def _check_urls(self) -> list[Finding]:
        try:
            patterns = list(_iter_patterns(get_resolver().url_patterns))
        except Exception as exc:  # a broken URLconf should not hide the rest of the report
            return [Finding(WARN, "urls", f"Could not load the URLconf: {exc}")]

        counts = {"admin": 0, "drf": 0, "async": 0, "sync": 0}
        for _, callback in patterns:
            counts[_classify_view(callback)] += 1

        findings = [
            Finding(
                OK,
                "urls",
                f"{len(patterns)} URL patterns: {counts['sync']} sync views, "
                f"{counts['async']} async views, {counts['drf']} DRF views, "
                f"{counts['admin']} admin.",
                "All of them keep working unchanged behind `api.mount_django('/')`; "
                "port endpoints to django-bolt handlers one at a time, hottest first.",
            )
        ]
        for module, label in _PORTABLE_FRAMEWORKS.items():
            if _installed(module):
                findings.append(
                    Finding(
                        INFO,
                        "urls",
                        f"{label} is installed.",
                        "See docs/MIGRATING.md for the endpoint-by-endpoint porting recipe. "
                        "`manage.py generate_resource app.Model` writes a typed API for a model.",
                    )
                )
        return findings

    def _check_middleware(self) -> list[Finding]:
        from django.utils.module_loading import import_string

        sync_only = []
        for path in settings.MIDDLEWARE:
            try:
                middleware = import_string(path)
            except ImportError:
                continue
            if not getattr(middleware, "async_capable", False):
                sync_only.append(path)
        if not sync_only:
            return [Finding(OK, "middleware", "Every middleware is async-capable.")]
        return [
            Finding(
                INFO,
                "middleware",
                f"{len(sync_only)} sync-only middleware: {', '.join(sync_only[:6])}.",
                "They work, but each one adds a thread hop per request on Django-served "
                "routes. django-bolt routes do not run Django middleware unless asked to.",
            )
        ]

    def _check_settings(self) -> list[Finding]:
        findings = []
        if settings.DEBUG:
            findings.append(
                Finding(INFO, "settings", "DEBUG is on; production checks are informational.")
            )
        weakness = is_weak_secret_key(settings.SECRET_KEY or "")
        if weakness:
            findings.append(
                Finding(
                    INFO if settings.DEBUG else FAIL,
                    "settings",
                    f"SECRET_KEY is weak: {weakness}.",
                    "Use a long random value in production.",
                )
            )
        if "*" in settings.ALLOWED_HOSTS:
            findings.append(
                Finding(
                    INFO if settings.DEBUG else FAIL,
                    "settings",
                    "ALLOWED_HOSTS contains '*'.",
                    "List the hostnames this service answers to.",
                )
            )
        if not getattr(settings, "BOLT_AUTHENTICATION_CLASSES", None):
            findings.append(
                Finding(
                    INFO,
                    "settings",
                    "BOLT_AUTHENTICATION_CLASSES is not set.",
                    "django-bolt routes are unauthenticated until you configure a backend "
                    "(e.g. SessionAuthentication to reuse Django logins, or JWTAuthentication).",
                )
            )
        findings.append(
            Finding(
                INFO,
                "settings",
                "Run `manage.py check --deploy` for Django's own production checklist.",
            )
        )
        return findings

    def _print(self, findings: list[Finding]) -> None:
        styles = {
            OK: self.style.SUCCESS("  ok  "),
            WARN: self.style.WARNING(" warn "),
            FAIL: self.style.ERROR(" FAIL "),
            INFO: self.style.NOTICE(" info "),
        }
        area = None
        for finding in findings:
            if finding.area != area:
                area = finding.area
                self.stdout.write(self.style.MIGRATE_HEADING(f"\n{area}"))
            self.stdout.write(f"[{styles[finding.status]}] {finding.message}")
            if finding.action:
                self.stdout.write(f"         -> {finding.action}")

        counts = {status: sum(1 for f in findings if f.status == status) for status in styles}
        self.stdout.write(
            f"\n{counts[OK]} ok, {counts[WARN]} warnings, {counts[FAIL]} failed, "
            f"{counts[INFO]} notes."
        )

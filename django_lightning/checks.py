"""System checks reported by ``manage.py check`` (and ``check --deploy``)."""

from __future__ import annotations

from django.conf import settings
from django.core.checks import Error, Info, Tags, Warning, register

from django_lightning.conf import DEFAULTS


@register(Tags.compatibility)
def check_lightning_settings(app_configs, **kwargs):
    issues = []
    overrides = getattr(settings, "LIGHTNING", None)
    if overrides is not None and not isinstance(overrides, dict):
        issues.append(Error("settings.LIGHTNING must be a dict.", id="django_lightning.E001"))
        return issues
    issues.extend(
        Warning(
            f"Unknown key '{key}' in settings.LIGHTNING.",
            hint=f"Known keys: {', '.join(sorted(DEFAULTS))}.",
            id="django_lightning.W001",
        )
        for key in overrides or {}
        if key not in DEFAULTS
    )
    return issues


# Registered under `compatibility`, not `database`: it reads settings only, and
# Django skips database-tagged checks unless `check --database` is passed.
@register(Tags.compatibility)
def check_database_connections(app_configs, **kwargs):
    issues = []
    for alias, config in settings.DATABASES.items():
        engine = config.get("ENGINE", "")
        if "postgresql" not in engine and "postgis" not in engine:
            continue
        pooled = bool((config.get("OPTIONS") or {}).get("pool"))
        max_age = config.get("CONN_MAX_AGE", 0)
        if pooled and max_age != 0:
            issues.append(
                Error(
                    f"DATABASES['{alias}'] enables the psycopg connection pool together with "
                    "CONN_MAX_AGE != 0.",
                    hint="Django requires CONN_MAX_AGE = 0 when OPTIONS['pool'] is set.",
                    id="django_lightning.E002",
                )
            )
        elif not pooled and max_age != 0:
            issues.append(
                Warning(
                    f"DATABASES['{alias}'] uses persistent connections (CONN_MAX_AGE != 0) "
                    "without a connection pool.",
                    hint=(
                        "Under async handlers, ORM calls run on worker threads and each "
                        "thread keeps its own persistent connection, which can exhaust the "
                        "server's connection limit. Set OPTIONS['pool'] (psycopg pool) with "
                        "CONN_MAX_AGE = 0, or put PgBouncer in front and use CONN_MAX_AGE = 0."
                    ),
                    id="django_lightning.W002",
                )
            )
    return issues


@register(Tags.security, deploy=True)
def check_deploy_safety(app_configs, **kwargs):
    issues = []
    if getattr(settings, "ENABLE_MCP_SERVER", False):
        issues.append(
            Error(
                "ENABLE_MCP_SERVER is on in a deployment check.",
                hint="The MCP server exposes developer tooling and must stay off in production.",
                id="django_lightning.E003",
            )
        )
    if getattr(settings, "CORS_ALLOW_ALL_ORIGINS", False):
        issues.append(
            Warning(
                "CORS_ALLOW_ALL_ORIGINS is enabled.",
                hint="List the browser origins that may call this API in CORS_ALLOWED_ORIGINS.",
                id="django_lightning.W003",
            )
        )
    return issues


@register(Tags.compatibility)
def check_native_extension(app_configs, **kwargs):
    from django_lightning.native import is_native_available

    if is_native_available():
        return []
    return [
        Info(
            "The django-lightning native extension is not installed; native query helpers "
            "are serving through the ORM.",
            hint=(
                "It is compiled from the Rust sources when the package is installed, which "
                "needs a Rust toolchain. Projects set up with `--no-rust` do not include "
                "those sources."
            ),
            id="django_lightning.I001",
        )
    ]


@register(Tags.admin)
def check_admin_charts(app_configs, **kwargs):
    """`lightning_charts` declarations must name real fields of the right type."""
    from django.apps import apps

    if not apps.is_installed("django.contrib.admin"):
        return []
    from django.contrib import admin

    from django_lightning.admin_ui.charts import Chart

    issues = []
    for model, model_admin in admin.site._registry.items():
        declared = getattr(model_admin, "lightning_charts", None) or ()
        for chart in declared:
            name = type(model_admin).__name__
            if not isinstance(chart, Chart):
                issues.append(
                    Error(
                        f"{name}.lightning_charts must contain Chart instances, not {chart!r}.",
                        hint="Use TimeSeries, Breakdown or ECharts from admin_ui.charts.",
                        obj=type(model_admin),
                        id="django_lightning.E010",
                    )
                )
                continue
            issues.extend(
                Error(
                    f"{name}.lightning_charts: {problem}",
                    obj=type(model_admin),
                    id="django_lightning.E011",
                )
                for problem in chart.check(model)
            )
    return issues

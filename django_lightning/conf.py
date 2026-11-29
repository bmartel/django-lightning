"""Settings read by django-lightning, with their defaults.

Everything is optional. Override individual keys with a ``LIGHTNING`` dict in
your Django settings::

    LIGHTNING = {
        "NATIVE_MAX_CONNECTIONS": 16,
        "LATENCY_BUDGET_MS": 150,
    }
"""

from __future__ import annotations

from typing import Any

from django.conf import settings

DEFAULTS: dict[str, Any] = {
    # --- Rust-native query path -------------------------------------------------
    # Master switch. When off (or when the extension is not installed) every
    # native helper transparently serves the same data through the ORM.
    "NATIVE_ENABLED": True,
    # Connections the native pool may open per server process, per database. This
    # is in addition to Django's own connections, so size both against the
    # database's connection limit and the number of server processes.
    "NATIVE_MAX_CONNECTIONS": 8,
    "NATIVE_ACQUIRE_TIMEOUT_MS": 5_000,
    # Client-side deadline for a native query (pool wait + execution + fetch).
    "NATIVE_QUERY_TIMEOUT_MS": 30_000,
    # Server-side statement_timeout (PostgreSQL), so a query the client has given
    # up on is cancelled instead of holding its connection. "auto" means one second
    # above NATIVE_QUERY_TIMEOUT_MS, or disabled when NATIVE_PREPARED_STATEMENTS is
    # off (i.e. behind a transaction-mode pooler: the value is sent as a startup
    # option, which PgBouncer rejects unless listed in ignore_startup_parameters).
    # Set a number of milliseconds, or None to disable.
    "NATIVE_STATEMENT_TIMEOUT_MS": "auto",
    # Set to False behind a transaction-mode pooler that cannot track prepared
    # statements (PgBouncer < 1.21, or max_prepared_statements = 0).
    "NATIVE_PREPARED_STATEMENTS": True,
    # Substrings that mark a column as sensitive. Matching columns are left out of
    # native model collections unless a field list names them explicitly.
    "SENSITIVE_FIELD_PATTERNS": (
        "password",
        "passwd",
        "secret",
        "token",
        "api_key",
        "apikey",
        "private_key",
        "key_hash",
        "salt",
        "otp",
        "ssn",
        "credit_card",
        "card_number",
        "cvv",
    ),
    # --- Latency budget ---------------------------------------------------------
    "LATENCY_BUDGET_MS": 100.0,
    # --- Background workers -----------------------------------------------------
    # Dotted path to the saq.Queue used to enqueue async data migrations, e.g.
    # "myapp.tasks.queue". Only needed for `manage.py async_migrate --enqueue`.
    "WORKER_QUEUE": None,
    # --- Lightning Admin (django_lightning.admin_ui) ----------------------------
    # Passed to the Alacris theme engine: {"seed": "#rrggbb"} derives the whole
    # light and dark colour scheme; "colors", "shape", "density" and "typography"
    # are accepted too. The typeface is Google Sans Flex, served from this
    # package's static files, so no font is fetched from another origin.
    "ADMIN_THEME": {"seed": "#0b57d0"},
    # A relation with more rows than this is not sent as a list of options; the
    # form looks rows up as you type instead.
    "ADMIN_MAX_CHOICES": 200,
    # Models ("app_label.modelname") that keep the stock admin pages. The same
    # opt-out per class is `lightning_admin = False` on a ModelAdmin.
    "ADMIN_CLASSIC_MODELS": (),
    # Keep the stock login page (a custom login template, a second factor).
    "ADMIN_CLASSIC_LOGIN": False,
    # The Django cache (a key of CACHES) holding the admin's home page data and
    # chart results. How long they are kept is set in the admin itself, under
    # "Admin settings". With several server processes use a shared cache (Redis)
    # so a change made through one process clears what the others hold.
    "ADMIN_CACHE_ALIAS": "default",
}


def get_setting(name: str) -> Any:
    """Return a django-lightning setting, falling back to its default."""
    overrides = getattr(settings, "LIGHTNING", None) or {}
    if name in overrides:
        return overrides[name]
    try:
        return DEFAULTS[name]
    except KeyError:
        raise KeyError(f"Unknown django-lightning setting: {name!r}") from None

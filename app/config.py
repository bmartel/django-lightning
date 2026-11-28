"""Typed environment settings for this project.

Add a typed field here to introduce a new setting; it is read from the
environment (or ``.env``), coerced and validated at startup. See
``django_lightning.env`` for the loading rules and production safety checks.
"""

from __future__ import annotations

import msgspec

from django_lightning.env import BaseEnvSettings


class EnvSettings(BaseEnvSettings, kw_only=True):
    # --- Core -------------------------------------------------------------------
    SECRET_KEY: str = ""
    DEBUG: bool = False
    ALLOWED_HOSTS: list[str] = msgspec.field(default_factory=list)
    CORS_ALLOWED_ORIGINS: list[str] = msgspec.field(default_factory=list)
    CSRF_TRUSTED_ORIGINS: list[str] = msgspec.field(default_factory=list)

    # --- Database ---------------------------------------------------------------
    DATABASE_URL: str = ""
    # psycopg connection pool per server process. Total connections opened are
    # roughly processes x (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS); keep that
    # under the database's max_connections (or the PgBouncer pool size).
    DB_POOL_MIN_SIZE: int = 1
    DB_POOL_MAX_SIZE: int = 8
    DB_POOL_TIMEOUT_SECONDS: int = 10
    # Set when PgBouncer (transaction mode) fronts the database: disables the
    # in-process pool and server-side prepared statements, which it cannot track.
    DB_USE_PGBOUNCER: bool = False
    NATIVE_DB_MAX_CONNECTIONS: int = 8

    # --- Cache / queue ----------------------------------------------------------
    REDIS_URL: str = "redis://localhost:6379/0"
    USE_REDIS_CACHE: bool = False
    WORKER_CONCURRENCY: int = 20

    # --- Auth -------------------------------------------------------------------
    # Signing key for API tokens. Leave empty to derive one from SECRET_KEY.
    JWT_SIGNING_KEY: str = ""
    JWT_ISSUER: str = "django-lightning"
    JWT_AUDIENCE: str = "django-lightning-api"
    JWT_ACCESS_TTL_SECONDS: int = 900
    JWT_REFRESH_TTL_SECONDS: int = 1_209_600  # 14 days
    # Open self-service sign-up. Turn off for invite-only or internal deployments.
    ALLOW_REGISTRATION: bool = True

    # --- HTTPS / proxy (only applied when DEBUG is off) -------------------------
    SECURE_SSL_REDIRECT: bool = True
    SECURE_HSTS_SECONDS: int = 3600
    SECURE_HSTS_PRELOAD: bool = False
    # Whether a TLS-terminating reverse proxy sits in front and sets
    # X-Forwarded-Proto. Turn off if the server is reachable directly, otherwise
    # clients could spoof the header.
    TRUST_PROXY_HEADERS: bool = True
    # Addresses or CIDR blocks of the reverse proxies whose X-Forwarded-For is
    # believed (used for per-client rate limiting).
    TRUSTED_PROXIES: list[str] = msgspec.field(default_factory=list)

    # --- Observability ----------------------------------------------------------
    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "text"  # "text" or "json"

    # --- Developer tooling (forced off unless DEBUG is on) ----------------------
    ENABLE_MCP_SERVER: bool = False

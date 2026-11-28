"""Django settings for the django-lightning starter project."""

from pathlib import Path

import dj_database_url
from django.utils.crypto import salted_hmac
from django_bolt.auth import JWTAuthentication

from app.config import EnvSettings

BASE_DIR = Path(__file__).resolve().parent.parent

# Typed, validated environment configuration (see app/config.py). Loading fails
# fast with a clear message if production safety rules are violated.
env = EnvSettings.load_from_env(base_dir=BASE_DIR)

SECRET_KEY = env.SECRET_KEY
DEBUG = env.DEBUG
ENABLE_MCP_SERVER = env.ENABLE_MCP_SERVER
ALLOWED_HOSTS = env.ALLOWED_HOSTS
CSRF_TRUSTED_ORIGINS = env.CSRF_TRUSTED_ORIGINS

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "corsheaders",
    "django_bolt",
    "django_lightning",
    "app.apps.CoreConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "corsheaders.middleware.CorsMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"

AUTH_USER_MODEL = "app.User"

# --------------------------------------------------------------------------- #
# Database
# --------------------------------------------------------------------------- #
# ORM calls from async handlers run on worker threads, and a persistent
# per-thread connection (CONN_MAX_AGE > 0) per thread would pile up connections.
# Use a real pool with CONN_MAX_AGE = 0 instead.
DATABASE_URL = env.DATABASE_URL
DATABASES = {"default": dj_database_url.parse(DATABASE_URL, conn_max_age=0)}

if DATABASES["default"].get("ENGINE") == "django.db.backends.postgresql":
    _db_options = DATABASES["default"].setdefault("OPTIONS", {})
    if env.DB_USE_PGBOUNCER:
        # PgBouncer already pools, and in transaction mode it cannot follow
        # session state, so no in-process pool and no server-side cursors.
        DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True
    else:
        # No CONN_HEALTH_CHECKS with the pool: it would add a round trip to every
        # checkout, and django-bolt already drains the pool when it meets a dead
        # connection.
        _db_options["pool"] = {
            "min_size": env.DB_POOL_MIN_SIZE,
            "max_size": max(env.DB_POOL_MAX_SIZE, env.DB_POOL_MIN_SIZE),
            "timeout": env.DB_POOL_TIMEOUT_SECONDS,
        }

# django-lightning (see django_lightning/conf.py for every option)
LIGHTNING = {
    "NATIVE_MAX_CONNECTIONS": env.NATIVE_DB_MAX_CONNECTIONS,
    "NATIVE_PREPARED_STATEMENTS": not env.DB_USE_PGBOUNCER,
    "WORKER_QUEUE": "app.tasks.queue",
}

# --------------------------------------------------------------------------- #
# Cache
# --------------------------------------------------------------------------- #
REDIS_URL = env.REDIS_URL
USE_REDIS_CACHE = env.USE_REDIS_CACHE
WORKER_CONCURRENCY = env.WORKER_CONCURRENCY

if USE_REDIS_CACHE:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }
else:
    # Per-process memory cache: fine for development, but each server process has
    # its own copy. Enable Redis for anything that must be shared.
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "django-lightning-cache",
        }
    }

# --------------------------------------------------------------------------- #
# Authentication
# --------------------------------------------------------------------------- #
PASSWORD_HASHERS = [
    # Argon2id is memory-hard (OWASP's first recommendation). Existing PBKDF2
    # hashes keep verifying and are upgraded transparently at next login.
    "django.contrib.auth.hashers.Argon2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2PasswordHasher",
    "django.contrib.auth.hashers.PBKDF2SHA1PasswordHasher",
    "django.contrib.auth.hashers.ScryptPasswordHasher",
]

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {
        "NAME": "django.contrib.auth.password_validation.MinimumLengthValidator",
        "OPTIONS": {"min_length": 10},
    },
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

# API tokens are signed with their own key so a leak of one secret does not
# compromise the other, and so tokens can be rotated without invalidating
# sessions. Unless JWT_SIGNING_KEY is set, the key is derived from SECRET_KEY.
_derived_jwt_key = salted_hmac(
    "django-lightning.jwt",
    "signing-key",
    secret=SECRET_KEY,
    algorithm="sha256",
).hexdigest()
JWT_SIGNING_KEY = env.JWT_SIGNING_KEY or _derived_jwt_key
JWT_ISSUER = env.JWT_ISSUER
JWT_AUDIENCE = env.JWT_AUDIENCE
JWT_ACCESS_TTL_SECONDS = env.JWT_ACCESS_TTL_SECONDS
JWT_REFRESH_TTL_SECONDS = env.JWT_REFRESH_TTL_SECONDS
ALLOW_REGISTRATION = env.ALLOW_REGISTRATION

# Default authentication for every django-bolt route that does not set `auth=`:
# access tokens are verified in Rust (signature, expiry, issuer, audience) before
# any Python runs. Routes stay public unless they also declare guards.
BOLT_AUTHENTICATION_CLASSES = [
    JWTAuthentication(
        secret=JWT_SIGNING_KEY,
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
    )
]

# --------------------------------------------------------------------------- #
# Internationalization / static files
# --------------------------------------------------------------------------- #
LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --------------------------------------------------------------------------- #
# CORS
# --------------------------------------------------------------------------- #
# Reflect any origin only in local development with no explicit allowlist.
CORS_ALLOWED_ORIGINS = env.CORS_ALLOWED_ORIGINS
CORS_ALLOW_ALL_ORIGINS = DEBUG and not CORS_ALLOWED_ORIGINS

# --------------------------------------------------------------------------- #
# Security headers and transport
# --------------------------------------------------------------------------- #
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
SECURE_CROSS_ORIGIN_OPENER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"

# Content Security Policy for Django-rendered pages (the admin). The JSON API
# serves no HTML; the interactive API docs are only mounted in DEBUG.
SECURE_CSP = {
    "default-src": ["'self'"],
    "frame-ancestors": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
    "object-src": ["'none'"],
}

# Reverse proxies whose X-Forwarded-For is believed by django-bolt (rate limits).
BOLT_TRUSTED_PROXIES = env.TRUSTED_PROXIES

if not DEBUG:
    if env.TRUST_PROXY_HEADERS:
        # Detect HTTPS behind a TLS-terminating proxy (Caddy, Fly, an ingress).
        SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SECURE_SSL_REDIRECT = env.SECURE_SSL_REDIRECT
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    # HSTS: start with a short max-age and raise it (to >= 31536000 before
    # enabling SECURE_HSTS_PRELOAD) once HTTPS is confirmed for every subdomain.
    SECURE_HSTS_SECONDS = env.SECURE_HSTS_SECONDS
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = env.SECURE_HSTS_PRELOAD and env.SECURE_HSTS_SECONDS >= 31_536_000

# Bound request sizes: Django views/forms and django-bolt uploads respectively.
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FIELDS = 1000
BOLT_MAX_UPLOAD_SIZE = 10 * 1024 * 1024

# --------------------------------------------------------------------------- #
# Logging
# --------------------------------------------------------------------------- #
LOG_LEVEL = env.LOG_LEVEL.upper()
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {
        "text": {
            "format": "{asctime} {levelname} {name} {message}",
            "style": "{",
        },
        "json": {"()": "django_lightning.logging.JsonFormatter"},
    },
    "handlers": {
        "console": {
            "class": "logging.StreamHandler",
            "formatter": "json" if env.LOG_FORMAT.lower() == "json" else "text",
        },
    },
    "root": {"handlers": ["console"], "level": LOG_LEVEL},
    "loggers": {
        # SQL statement logging is opt-in (LOG_LEVEL=DEBUG): it is very verbose.
        "django.db.backends": {"level": LOG_LEVEL if LOG_LEVEL == "DEBUG" else "WARNING"},
    },
}

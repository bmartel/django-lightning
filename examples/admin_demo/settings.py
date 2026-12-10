"""Settings for the Lightning Admin demo project.

Run locally with:
    just demo-admin
or directly:
    uv run examples/admin_demo/manage.py migrate
    uv run examples/admin_demo/manage.py seed_demo
    uv run examples/admin_demo/manage.py runbolt --dev
"""

from __future__ import annotations

import os
from pathlib import Path

import dj_database_url
import msgspec

from django_lightning.env import BaseEnvSettings

BASE_DIR = Path(__file__).resolve().parent


class DemoEnvSettings(BaseEnvSettings, kw_only=True):
    SECRET_KEY: str = ""
    DEBUG: bool = True
    DATABASE_URL: str = ""
    ALLOWED_HOSTS: list[str] = msgspec.field(default_factory=list)
    ADMIN_THEME_SEED: str = "#0b57d0"


# Local showcase defaults to DEBUG=1 so it boots without an .env file.
env = DemoEnvSettings.load_from_env(
    env_dict={"DEBUG": "1", **os.environ},
    base_dir=BASE_DIR,
)

SECRET_KEY = env.SECRET_KEY
DEBUG = env.DEBUG
ALLOWED_HOSTS = env.ALLOWED_HOSTS

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django_bolt",
    "django_lightning",
    "examples.admin_demo.apps.AdminDemoConfig",
    "examples.admin_demo.catalog.apps.CatalogConfig",
    "examples.admin_demo.commerce.apps.CommerceConfig",
    "examples.admin_demo.support.apps.SupportConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.middleware.csp.ContentSecurityPolicyMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "examples.admin_demo.urls"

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

DATABASES = {"default": dj_database_url.parse(env.DATABASE_URL, conn_max_age=0)}

CACHES = {
    "default": {
        "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
        "LOCATION": "lightning-admin-demo-cache",
    }
}

LIGHTNING = {
    "ADMIN_THEME": {"seed": env.ADMIN_THEME_SEED},
    "ADMIN_MAX_CHOICES": 200,
}

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Verify Lightning Admin works under a strict Content Security Policy.
SECURE_CSP = {
    "default-src": ["'self'"],
    "frame-ancestors": ["'none'"],
    "base-uri": ["'self'"],
    "form-action": ["'self'"],
    "object-src": ["'none'"],
}

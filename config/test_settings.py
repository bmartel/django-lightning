"""Settings used by the test suite (``DJANGO_SETTINGS_MODULE=config.test_settings``).

Tests run in development mode with a throwaway key, so no ``.env`` is required
and production code carries no "am I under test?" branches.
"""

import os
import secrets

os.environ.setdefault("DEBUG", "1")
os.environ.setdefault("SECRET_KEY", f"test-only-{secrets.token_urlsafe(48)}")

from config.settings import *  # noqa: E402, F403
from config.settings import BASE_DIR, DATABASES, INSTALLED_APPS  # noqa: E402

# Models that exist only to exercise the engine against every column type.
INSTALLED_APPS = [*INSTALLED_APPS, "tests.sampleapp"]

# Cheap password hashing keeps the suite fast; production hashers stay as configured.
PASSWORD_HASHERS = ["django.contrib.auth.hashers.MD5PasswordHasher"]

if DATABASES["default"]["ENGINE"].endswith("sqlite3"):
    # Use a file-backed test database: the native engine opens its own connections
    # and cannot see SQLite's in-memory (per-process, per-library) databases.
    DATABASES["default"].setdefault("TEST", {})["NAME"] = str(BASE_DIR / ".test-db.sqlite3")

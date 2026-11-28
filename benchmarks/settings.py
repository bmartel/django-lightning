"""Settings for the benchmark harness: the starter project plus the benchmark app.

    DJANGO_SETTINGS_MODULE=benchmarks.settings uv run manage.py runbolt --processes 4

Django REST Framework is installed here only as the baseline being measured.
"""

from config.settings import *  # noqa: F403
from config.settings import INSTALLED_APPS

INSTALLED_APPS = [*INSTALLED_APPS, "rest_framework", "benchmarks"]
ROOT_URLCONF = "benchmarks.urls"

REST_FRAMEWORK = {
    # Benchmark the serialization path, not authentication or the browsable API.
    "DEFAULT_AUTHENTICATION_CLASSES": [],
    "DEFAULT_PERMISSION_CLASSES": [],
    "DEFAULT_RENDERER_CLASSES": ["rest_framework.renderers.JSONRenderer"],
    "UNAUTHENTICATED_USER": None,
}

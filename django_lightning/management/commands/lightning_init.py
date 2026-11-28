"""Create the django-bolt entry point for an existing Django project.

Usage:
    python manage.py lightning_init
    python manage.py lightning_init --dry-run

Writes ``api.py`` next to the project's settings module. django-bolt discovers it
automatically, so afterwards ``python manage.py runbolt`` serves the project:
django-bolt routes first, and every other URL through your existing URLconf.
"""

from __future__ import annotations

import importlib
from pathlib import Path
from typing import Any

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

TEMPLATE = '''"""django-bolt entry point. Serve the project with `python manage.py runbolt`."""

from django_bolt import BoltAPI

from django_lightning.health import register_health_routes

api = BoltAPI()

# /health/live for liveness probes, /health/ready (and /health) for readiness.
register_health_routes(api)

# Add django-bolt routes here, or import modules that register them. Requests are
# matched against django-bolt routes first.
#
#     from django_lightning.native import native_json_response
#
#     @api.get("/api/v2/orders")
#     async def orders(request):
#         queryset = Order.objects.filter(...).values("id", "total")[:100]
#         return await native_json_response(queryset)

# Everything else is handled by the existing Django URLconf, unchanged: views,
# Django REST Framework, the admin, and all of settings.MIDDLEWARE.
api.mount_django("/")
'''


class Command(BaseCommand):
    help = "Write an api.py that puts django-bolt in front of the existing URLconf."
    requires_system_checks: list[str] = []

    def add_arguments(self, parser):
        parser.add_argument("--dry-run", action="store_true", help="Print instead of writing.")
        parser.add_argument("--force", action="store_true", help="Overwrite an existing api.py.")

    def handle(self, *args: Any, **options: Any) -> None:
        settings_module = importlib.import_module(settings.SETTINGS_MODULE)
        settings_file = getattr(settings_module, "__file__", None)
        if not settings_file:
            raise CommandError("Could not locate the settings module on disk.")

        # Settings may live in a package (`config/settings/production.py`); the
        # entry point belongs to the top-level project package in either case.
        project_package = settings.SETTINGS_MODULE.split(".")[0]
        package_dir = Path(settings_file).resolve().parent
        while package_dir.name != project_package and package_dir.parent != package_dir:
            package_dir = package_dir.parent
        if package_dir.name != project_package:
            package_dir = Path(settings_file).resolve().parent
        target = package_dir / "api.py"

        if options["dry_run"]:
            self.stdout.write(self.style.MIGRATE_HEADING(f"# {target}"))
            self.stdout.write(TEMPLATE)
            return
        if target.exists() and not options["force"]:
            raise CommandError(f"{target} already exists. Use --force to replace it.")

        target.write_text(TEMPLATE, encoding="utf-8")
        self.stdout.write(self.style.SUCCESS(f"Created {target}"))
        self.stdout.write("Next:")
        self.stdout.write("  1. python manage.py migrate            # django-lightning tables")
        self.stdout.write("  2. python manage.py runbolt --dev       # serve everything")
        self.stdout.write("  3. python manage.py lightning_doctor    # readiness report")

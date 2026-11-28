"""Seed synthetic users for local development and load testing.

Usage:
    uv run manage.py seed_db --users 1000
    uv run manage.py seed_db --users 1000 --password 'a-local-dev-password'
"""

import time
import uuid

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand, CommandError

User = get_user_model()

BATCH_SIZE = 1000


class Command(BaseCommand):
    help = "Seed synthetic users for development and load testing."

    def add_arguments(self, parser):
        parser.add_argument(
            "--users", type=int, default=50, help="Number of users to create (default: 50)."
        )
        parser.add_argument(
            "--password",
            default=None,
            help=(
                "Password shared by the seeded users. Without it they get unusable "
                "passwords and cannot log in."
            ),
        )
        parser.add_argument(
            "--force",
            action="store_true",
            help="Allow seeding when DEBUG is off (never do this against production data).",
        )

    def handle(self, *args, **options):
        count = options["users"]
        if count <= 0:
            self.stdout.write(self.style.WARNING("No users to seed."))
            return
        if not settings.DEBUG and not options["force"]:
            raise CommandError("Refusing to seed synthetic data with DEBUG off (use --force).")

        self.stdout.write(f"Seeding {count} synthetic users...")
        started = time.perf_counter()

        # Hash once and reuse it: password hashing is deliberately slow, and
        # hashing per user would dominate the run for no benefit in seed data.
        password_hash = make_password(options["password"])
        run_id = uuid.uuid4().hex[:8]
        created = 0

        for start in range(1, count + 1, BATCH_SIZE):
            batch = [
                User(
                    username=f"seed_{run_id}_{i}",
                    email=f"seed_{run_id}_{i}@example.com",
                    password=password_hash,
                    bio=f"Synthetic test user profile #{i}",
                )
                for i in range(start, min(start + BATCH_SIZE, count + 1))
            ]
            created += len(User.objects.bulk_create(batch, batch_size=BATCH_SIZE))

        elapsed = time.perf_counter() - started
        self.stdout.write(
            self.style.SUCCESS(
                f"Seeded {created} users in {elapsed:.2f}s. Total users: {User.objects.count()}"
            )
        )

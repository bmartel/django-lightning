"""Create the benchmark table and fill it with deterministic rows."""

import datetime as dt
import random
from decimal import Decimal

from django.core.management.base import BaseCommand
from django.db import connection

from benchmarks.models import BenchItem

CATEGORIES = ("tools", "toys", "books", "garden", "kitchen", "audio", "sport", "office")
WORDS = [
    "durable",
    "compact",
    "lightweight",
    "ergonomic",
    "wireless",
    "stainless",
    "modular",
    "portable",
    "adjustable",
    "premium",
    "classic",
    "recycled",
    "waterproof",
    "rechargeable",
    "foldable",
]


class Command(BaseCommand):
    help = "Seed the benchmark table (drops and recreates it)."

    def add_arguments(self, parser):
        parser.add_argument("--rows", type=int, default=10_000)

    def handle(self, *args, **options):
        rows = options["rows"]
        existing = connection.introspection.table_names()
        with connection.schema_editor() as editor:
            if BenchItem._meta.db_table in existing:
                editor.delete_model(BenchItem)
            editor.create_model(BenchItem)

        rng = random.Random(20260727)  # noqa: S311 - reproducible test data, not security  # nosec B311
        start = dt.datetime(2026, 1, 1, tzinfo=dt.UTC)
        items = []
        for i in range(1, rows + 1):
            created = start + dt.timedelta(seconds=i * 37)
            items.append(
                BenchItem(
                    sku=f"SKU-{i:08d}",
                    name=" ".join(rng.sample(WORDS, 3)).title(),
                    description=" ".join(rng.choices(WORDS, k=24)),
                    category=rng.choice(CATEGORIES),
                    price=Decimal(rng.randrange(100, 99_999)) / 100,
                    quantity=rng.randrange(0, 5_000),
                    rating=round(rng.uniform(1, 5), 2),
                    is_active=rng.random() > 0.1,
                    created_at=created,
                    updated_at=created + dt.timedelta(minutes=rng.randrange(0, 10_000)),
                )
            )
        BenchItem.objects.bulk_create(items, batch_size=2_000)
        self.stdout.write(self.style.SUCCESS(f"Seeded {rows} benchmark rows."))

import threading
import time
import uuid

import pytest

from django_lightning import fields
from django_lightning.fields import UUID7Field, gen_uuid7


def _timestamp_ms(value: uuid.UUID) -> int:
    return value.int >> 80


@pytest.fixture(params=["stdlib", "fallback"])
def generator(request, monkeypatch):
    """Exercise both the stdlib implementation (3.14+) and the built-in fallback."""
    if request.param == "stdlib":
        if not hasattr(uuid, "uuid7"):
            pytest.skip("uuid.uuid7 needs Python 3.14+")
        return gen_uuid7
    monkeypatch.delattr(uuid, "uuid7", raising=False)
    return gen_uuid7


def test_generates_rfc_9562_version_7(generator):
    value = generator()
    assert isinstance(value, uuid.UUID)
    assert value.version == 7
    assert value.variant == uuid.RFC_4122
    # The leading 48 bits are the Unix timestamp in milliseconds.
    assert abs(_timestamp_ms(value) - time.time_ns() // 1_000_000) < 5_000


def test_ids_are_unique_and_strictly_increasing(generator):
    values = [generator() for _ in range(20_000)]
    assert len(set(values)) == len(values)
    assert values == sorted(values)


def test_fallback_is_monotonic_across_threads(monkeypatch):
    monkeypatch.delattr(uuid, "uuid7", raising=False)
    results: list[list[uuid.UUID]] = [[] for _ in range(8)]

    def worker(bucket):
        bucket.extend(gen_uuid7() for _ in range(2_000))

    threads = [threading.Thread(target=worker, args=(bucket,)) for bucket in results]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    everything = [value for bucket in results for value in bucket]
    assert len(set(everything)) == len(everything)
    # Within each thread, generation order is sort order.
    assert all(bucket == sorted(bucket) for bucket in results)


def test_fallback_never_goes_backwards_when_the_clock_does(monkeypatch):
    monkeypatch.delattr(uuid, "uuid7", raising=False)
    now = time.time_ns()
    first = gen_uuid7()
    # Simulate the wall clock stepping back by ten seconds (NTP correction).
    monkeypatch.setattr(fields.time, "time_ns", lambda: now - 10_000_000_000)
    second = gen_uuid7()
    assert second > first


def test_fallback_survives_counter_exhaustion_within_one_millisecond(monkeypatch):
    monkeypatch.delattr(uuid, "uuid7", raising=False)
    frozen = time.time_ns()
    monkeypatch.setattr(fields.time, "time_ns", lambda: frozen)
    # More IDs than the 12-bit counter holds, all in the same clock millisecond.
    values = [gen_uuid7() for _ in range(10_000)]
    assert len(set(values)) == len(values)
    assert values == sorted(values)
    assert all(value.version == 7 for value in values)


def test_uuid7_field_defaults():
    field = UUID7Field(primary_key=True)
    assert field.primary_key is True
    assert field.editable is False
    assert field.default().version == 7

    # Explicit options are respected, and the field serializes for migrations.
    custom = UUID7Field(editable=True, default=uuid.uuid4)
    assert custom.editable is True
    assert custom.default is uuid.uuid4
    _, path, _, kwargs = UUID7Field().deconstruct()
    assert path == "django_lightning.fields.UUID7Field"
    assert kwargs["default"] is gen_uuid7


@pytest.mark.django_db
def test_uuid7_field_on_a_model():
    from tests.sampleapp.models import Ticket

    first = Ticket.objects.create(title="first")
    second = Ticket.objects.create(title="second")
    assert first.pk.version == 7
    assert list(Ticket.objects.order_by("pk").values_list("title", flat=True)) == [
        "first",
        "second",
    ]
    assert second.pk > first.pk

"""Helpers for calling your own PyO3 functions from async handlers."""

import msgspec
import pytest

import django_lightning
from django_lightning.native import (
    is_native_available,
    native_async,
    native_json,
    native_version,
    run_native,
)

needs_extension = pytest.mark.skipif(not is_native_available(), reason="native extension not built")


class SamplePayload(msgspec.Struct):
    name: str
    count: int


@needs_extension
def test_native_extension_is_versioned_with_the_package():
    assert native_version() == django_lightning.__version__


def test_missing_extension_is_reported_not_raised(monkeypatch):
    from django_lightning import native

    monkeypatch.setattr(native, "_native", None)
    monkeypatch.setattr(native, "HAS_NATIVE", False)
    assert native.is_native_available() is False
    assert native.native_version() is None
    assert native.pool_stats() == []
    native.close_pools()  # a no-op, not an error


async def test_run_native_executor():
    def add(a: int, b: int) -> int:
        return a + b

    assert await run_native(add, 10, 20) == 30
    assert await run_native(add, 10, b=5) == 15


async def test_native_async_decorator_preserves_metadata():
    def add_numbers(x: int, y: int) -> int:
        """Add two numbers."""
        return x + y

    async_add = native_async(add_numbers)
    assert await async_add(15, 25) == 40
    assert async_add.__name__ == "add_numbers"
    assert async_add.__doc__ == "Add two numbers."


async def test_native_json_decorator_validates_the_response():
    def echo(raw: bytes) -> bytes:
        return raw

    typed_echo = native_json(echo, response_type=SamplePayload)
    decoded = await typed_echo(SamplePayload(name="bolt", count=100))
    assert decoded == SamplePayload(name="bolt", count=100)

    def wrong_shape(raw: bytes) -> bytes:
        return b'{"name": "bolt", "count": "not a number"}'

    with pytest.raises(msgspec.ValidationError):
        await native_json(wrong_shape, response_type=SamplePayload)(SamplePayload("a", 1))


@needs_extension
async def test_bytes_round_trip_through_rust():
    from django_lightning import _native

    process = native_async(_native.process_raw_bytes)
    payload = b"hello django-lightning \x00\xff"
    assert await process(payload) == payload

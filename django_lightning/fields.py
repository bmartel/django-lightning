"""UUIDv7 model field: time-ordered 128-bit keys that index like sequential IDs."""

from __future__ import annotations

import os
import threading
import time
import uuid
from typing import Any

from django.db import models

# Serializes the monotonic counter of the fallback generator so IDs minted in the
# same millisecond on different threads stay strictly increasing.
_MONO_LOCK = threading.Lock()
_last_ts_ms = -1
_counter = 0


def _uuid7_fallback() -> uuid.UUID:
    """RFC 9562 UUIDv7 with a monotonic sub-millisecond counter (method 1).

    The 12-bit ``rand_a`` field counts up for IDs minted within one millisecond, so
    ordering holds at finer than millisecond granularity. If the wall clock steps
    backwards, the last timestamp is kept so IDs never go back in time.
    """
    global _last_ts_ms, _counter
    with _MONO_LOCK:
        ts_ms = time.time_ns() // 1_000_000
        if ts_ms > _last_ts_ms:
            _last_ts_ms = ts_ms
            # Start below the top of the range so the counter has room to grow.
            _counter = int.from_bytes(os.urandom(2), "big") & 0x07FF
        else:
            _counter += 1
            if _counter > 0x0FFF:
                # Counter exhausted for this millisecond: borrow the next one.
                _last_ts_ms += 1
                _counter = 0
        ts_ms = _last_ts_ms & 0xFFFF_FFFF_FFFF
        rand_a = _counter

    rand_b = int.from_bytes(os.urandom(8), "big") & 0x3FFF_FFFF_FFFF_FFFF
    high = (ts_ms << 16) | (0x7 << 12) | rand_a
    low = (0x2 << 62) | rand_b
    return uuid.UUID(int=(high << 64) | low)


def gen_uuid7() -> uuid.UUID:
    """Generate a time-ordered UUIDv7.

    Uses ``uuid.uuid7`` from the standard library on Python 3.14+ and an
    equivalent pure-Python implementation on older versions.
    """
    stdlib_uuid7 = getattr(uuid, "uuid7", None)
    if stdlib_uuid7 is not None:
        return stdlib_uuid7()
    return _uuid7_fallback()


class UUID7Field(models.UUIDField):
    """``UUIDField`` that defaults to a UUIDv7.

    Random UUIDv4 keys scatter inserts across the whole B-tree index; UUIDv7 keys
    are time-ordered, so new rows land together at the end of the index like an
    auto-incrementing key would, while still being generatable anywhere.
    """

    description = "Time-ordered UUIDv7"

    def __init__(self, *args: Any, **kwargs: Any) -> None:
        kwargs.setdefault("default", gen_uuid7)
        kwargs.setdefault("editable", False)
        super().__init__(*args, **kwargs)

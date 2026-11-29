"""Caching for the admin's home page data and chart results.

Counts and charts are aggregates over whole tables; computing them on every
visit is wasted work on a large site. Results are kept in a Django cache for a
time set in the admin itself (``AdminSettings``) and are scoped to the user who
asked: a ``ModelAdmin`` may show different rows to different people, so one
person's numbers are never served to another.

Everything is cleared at once when a change is made through the admin (the
entries carry a generation number, and the generation moves on), so what the
admin shows never lags behind what was just done in it. Changes made elsewhere
(an API, a worker) appear when the entry expires, or when the user refreshes.
"""

from __future__ import annotations

import hashlib
import json
import logging
import time
from collections.abc import Callable
from typing import Any

from django.core.cache import BaseCache, caches
from django.core.serializers.json import DjangoJSONEncoder
from django.utils import timezone
from django.utils.translation import get_language

from django_lightning.conf import get_setting

logger = logging.getLogger("django_lightning.admin_ui")

PREFIX = "lightning_admin"
GENERATION_KEY = f"{PREFIX}:generation"


def backend() -> BaseCache:
    return caches[get_setting("ADMIN_CACHE_ALIAS")]


def _generation(cache: BaseCache) -> str:
    value = cache.get(GENERATION_KEY)
    if value is None:
        value = str(time.time_ns())
        # No expiry: an expired generation would only cost one recomputation,
        # but there is no reason to pay it.
        cache.add(GENERATION_KEY, value, timeout=None)
        value = cache.get(GENERATION_KEY, value)
    return str(value)


def invalidate() -> None:
    """Forget everything cached. Called after any change made through the admin."""
    try:
        backend().set(GENERATION_KEY, str(time.time_ns()), timeout=None)
    except Exception:  # noqa: BLE001 - a cache outage must not fail the save
        logger.warning("Could not clear the admin cache", exc_info=True)


def _key(cache: BaseCache, request: Any, site_name: str, scope: str) -> str:
    identity = f"{site_name}|{request.user.pk}|{get_language()}|{scope}"
    digest = hashlib.sha256(identity.encode()).hexdigest()[:32]
    return f"{PREFIX}:{_generation(cache)}:{digest}"


def cached(
    request: Any,
    site_name: str,
    scope: str,
    seconds: int,
    build: Callable[[], dict[str, Any]],
    *,
    refresh: bool = False,
) -> dict[str, Any]:
    """``build()`` for this user, from the cache when a fresh copy is there.

    The result gains ``"cache"``: when it was computed and for how long it is
    kept, so the interface can say how old the numbers are. ``refresh`` computes
    it again and replaces the stored copy.
    """
    if seconds <= 0:
        return {**build(), "cache": {"seconds": 0, "at": timezone.now().isoformat(), "hit": False}}
    try:
        cache = backend()
        key = _key(cache, request, site_name, scope)
        stored = None if refresh else cache.get(key)
    except Exception:  # noqa: BLE001 - serve uncached rather than fail the page
        logger.warning("Admin cache unavailable; computing without it", exc_info=True)
        return {**build(), "cache": {"seconds": 0, "at": timezone.now().isoformat(), "hit": False}}
    if stored is not None:
        data = json.loads(stored)
        data["cache"]["hit"] = True
        return data
    data = {
        **build(),
        "cache": {"seconds": seconds, "at": timezone.now().isoformat(), "hit": False},
    }
    try:
        # Stored as JSON: the same bytes on every backend, and nothing lazy or
        # unpicklable can reach the cache.
        cache.set(key, json.dumps(data, cls=DjangoJSONEncoder), timeout=seconds)
    except Exception:  # noqa: BLE001
        logger.warning("Could not store an admin cache entry", exc_info=True)
    return data

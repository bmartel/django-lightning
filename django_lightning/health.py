"""Liveness and readiness endpoints.

Two probes, because they answer different questions:

- ``/health/live`` says the process is up and able to answer. It touches no
  dependency, so a database outage does not make an orchestrator restart every
  pod at once (which would turn a recoverable blip into a full outage).
- ``/health/ready`` (also served at ``/health``) says the instance can do useful
  work right now: the database and cache answer. Failing it takes the instance
  out of load-balancer rotation without killing it.
"""

from __future__ import annotations

import asyncio
import logging

import msgspec
from asgiref.sync import sync_to_async
from django.core.cache import cache
from django.db import connections
from django_bolt import BoltAPI, Response

import django_lightning
from django_lightning.native import is_native_available

logger = logging.getLogger("django_lightning.health")

# A dependency that does not answer within this window counts as down.
CHECK_TIMEOUT_SECONDS = 2.0


class LivenessOut(msgspec.Struct):
    status: str
    version: str


class HealthCheckOut(msgspec.Struct):
    status: str
    database: str
    cache: str
    version: str
    native: bool = False


def _ping_database(alias: str) -> None:
    # SELECT 1 never scans a table, so the probe is O(1) at any data size.
    with connections[alias].cursor() as cursor:
        cursor.execute("SELECT 1")
        cursor.fetchone()


async def _database_ok(alias: str) -> bool:
    try:
        await asyncio.wait_for(
            sync_to_async(_ping_database)(alias),
            timeout=CHECK_TIMEOUT_SECONDS,
        )
        return True
    except Exception:
        logger.warning("Health check: database '%s' is not reachable.", alias, exc_info=True)
        return False


async def _cache_ok() -> bool:
    try:
        # A read exercises the connection without writing a key on every probe.
        await asyncio.wait_for(cache.aget("django_lightning:health"), timeout=CHECK_TIMEOUT_SECONDS)
        return True
    except Exception:
        logger.warning("Health check: cache is not reachable.", exc_info=True)
        return False


def register_health_routes(
    api: BoltAPI,
    *,
    version: str | None = None,
    database: str = "default",
    cache_required: bool = False,
) -> None:
    """Register ``/health/live``, ``/health/ready`` and ``/health``.

    Args:
        version: Version string to report (defaults to the django-lightning version).
        database: Database alias the readiness probe pings.
        cache_required: Treat an unreachable cache as not ready (HTTP 503). By
            default a cache outage reports ``degraded`` with HTTP 200, since the
            application can still serve requests without it.
    """
    reported_version = version or django_lightning.__version__

    @api.get(
        "/health/live",
        response_model=LivenessOut,
        tags=["Health"],
        summary="Liveness probe",
        description="The process is running. Checks no external dependency.",
    )
    async def liveness():
        return {"status": "ok", "version": reported_version}

    async def readiness():
        db_ok, cache_ok = await asyncio.gather(_database_ok(database), _cache_ok())
        ready = db_ok and (cache_ok or not cache_required)
        if db_ok and cache_ok:
            status = "ok"
        elif ready:
            status = "degraded"
        else:
            status = "down"
        body = HealthCheckOut(
            status=status,
            database="connected" if db_ok else "disconnected",
            cache="connected" if cache_ok else "disconnected",
            version=reported_version,
            native=is_native_available(),
        )
        # A non-2xx status is what load balancers and orchestrators act on.
        return Response(msgspec.json.encode(body), status_code=200 if ready else 503)

    for path, summary in (("/health/ready", "Readiness probe"), ("/health", "Health check")):
        api.get(
            path,
            tags=["Health"],
            summary=summary,
            description="Database and cache connectivity. Returns 503 when not ready.",
        )(readiness)

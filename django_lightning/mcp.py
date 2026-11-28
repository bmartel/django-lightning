"""Developer MCP server: schema, query plans, migrations and latency for AI tooling.

These tools exist to help a developer (and their coding assistant) inspect a
local project. They are powerful by design, so the server:

- only mounts when ``settings.DEBUG`` and ``settings.ENABLE_MCP_SERVER`` are both on;
- answers only loopback ``Host`` headers and rejects browser requests from any
  non-loopback ``Origin`` (a web page you visit cannot drive it);
- never executes arbitrary SQL: query analysis accepts one read-only statement,
  plans it without running it, and rolls the transaction back;
- only enqueues job functions that were explicitly allow-listed.

Do not weaken those guards to expose it on a network.
"""

from __future__ import annotations

from collections.abc import Iterable, Sequence
from typing import Any

from django.apps import apps
from django.conf import settings
from django.contrib.auth import get_user_model

import django_lightning
from django_lightning.middleware import LATENCY_TRACKER
from django_lightning.native import is_native_available, native_version, pool_stats
from django_lightning.profiling import QueryScalabilityProfiler, UnsafeSQLError

# Django's own bookkeeping tables add noise to schema introspection.
_FRAMEWORK_APP_LABELS = frozenset({"admin", "auth", "contenttypes", "sessions"})

_LOOPBACK_HOSTS = ("localhost", "127.0.0.1", "[::1]")


def _loopback_origins(ports: Iterable[int]) -> list[str]:
    return [f"http://{host}:{port}" for host in _LOOPBACK_HOSTS for port in ports] + [
        f"http://{host}" for host in _LOOPBACK_HOSTS
    ]


def mcp_enabled() -> bool:
    return bool(getattr(settings, "DEBUG", False) and getattr(settings, "ENABLE_MCP_SERVER", False))


def setup_mcp_server(
    api: Any,
    *,
    queue: Any = None,
    enqueueable_jobs: Sequence[str] = (),
    name: str = "django-lightning-mcp",
    ports: Sequence[int] = (8000,),
):
    """Mount the developer MCP server on ``api`` at ``/mcp``.

    Returns the ``MCP`` instance, or ``None`` when the server is disabled (always
    the case outside debug mode) or ``bolt-mcp`` is not installed.

    Args:
        queue: Optional ``saq.Queue`` used by the ``enqueue_job`` tool.
        enqueueable_jobs: Names of job functions the ``enqueue_job`` tool may
            enqueue. Empty means the tool is not registered.
        name: Server name reported to MCP clients.
        ports: Local ports the dev server listens on, used to build the allowed
            browser origins.
    """
    if not mcp_enabled():
        return None
    try:
        from bolt_mcp import MCP
    except ImportError:
        return None

    mcp = MCP(name, django_lightning.__version__)
    allowed_jobs = frozenset(enqueueable_jobs)

    @mcp.tool(
        name="count_users",
        description="Return the number of user accounts in the database.",
    )
    async def count_users() -> dict[str, Any]:
        return {"count": await get_user_model().objects.acount()}

    @mcp.tool(
        name="inspect_db_schema",
        description="List installed Django models with their tables, fields and indexes.",
    )
    async def inspect_db_schema() -> dict[str, Any]:
        models_info = []
        for model in apps.get_models():
            opts = model._meta
            if opts.app_label in _FRAMEWORK_APP_LABELS:
                continue
            fields = [
                {
                    "name": field.name,
                    "column": field.column,
                    "type": field.get_internal_type(),
                    "primary_key": field.primary_key,
                    "unique": field.unique,
                    "db_index": getattr(field, "db_index", False),
                    "nullable": field.null,
                    "related_model": (
                        field.related_model._meta.label if field.related_model else None
                    ),
                }
                for field in opts.concrete_fields
            ]
            models_info.append(
                {
                    "app_label": opts.app_label,
                    "model_name": opts.model_name,
                    "db_table": opts.db_table,
                    "fields": fields,
                    "indexes": [{"name": idx.name, "fields": idx.fields} for idx in opts.indexes],
                    "constraints": [type(c).__name__ + ":" + c.name for c in opts.constraints],
                }
            )
        return {"models": models_info}

    @mcp.tool(
        name="run_query_explain",
        description=(
            "Plan (never execute) a single read-only SQL statement and report unindexed "
            "table scans, in-memory sorts and unindexed joins."
        ),
    )
    async def run_query_explain(sql: str) -> dict[str, Any]:
        try:
            report = await QueryScalabilityProfiler.analyze_raw_sql(sql)
        except UnsafeSQLError as exc:
            return {"error": str(exc)}
        return {
            "is_scalable": report.is_scalable,
            "total_cost": report.total_cost,
            "detected_issues": report.detected_issues,
            "suggested_fixes": report.suggested_fixes,
            "execution_nodes": report.execution_nodes,
            "sql_query": report.sql_query,
        }

    @mcp.tool(
        name="get_async_migration_status",
        description="List background data migrations with their status and progress.",
    )
    async def get_async_migration_status() -> dict[str, Any]:
        from django_lightning.models import AsyncMigration

        migrations = [
            {
                "id": m.id,
                "name": m.name,
                "status": m.status,
                "processed_count": m.processed_count,
                "total_count": m.total_count,
                "error_message": m.error_message,
                "started_at": m.started_at.isoformat() if m.started_at else None,
                "heartbeat_at": m.heartbeat_at.isoformat() if m.heartbeat_at else None,
                "completed_at": m.completed_at.isoformat() if m.completed_at else None,
            }
            async for m in AsyncMigration.objects.all()
        ]
        return {"migrations": migrations}

    if queue is not None and allowed_jobs:

        @mcp.tool(
            name="enqueue_job",
            description=(
                "Enqueue a background job. Allowed job names: " + ", ".join(sorted(allowed_jobs))
            ),
        )
        async def enqueue_job(
            function_name: str, kwargs: dict[str, Any] | None = None
        ) -> dict[str, Any]:
            if function_name not in allowed_jobs:
                return {"error": f"Job '{function_name}' is not allow-listed for MCP."}
            job = await queue.enqueue(function_name, **(kwargs or {}))
            return {
                "status": "enqueued" if job else "duplicate",
                "job_id": job.id if job else None,
                "function": function_name,
            }

    @mcp.tool(
        name="get_latency_metrics",
        description="Request latency statistics for this server process.",
    )
    async def get_latency_metrics() -> dict[str, Any]:
        return LATENCY_TRACKER.get_stats()

    @mcp.tool(
        name="get_native_engine_status",
        description="Whether the Rust-native query engine is active, and its pool occupancy.",
    )
    async def get_native_engine_status() -> dict[str, Any]:
        return {
            "available": is_native_available(),
            "version": native_version(),
            "pools": pool_stats(),
        }

    api.mount_mcp(
        mcp,
        allowed_hosts=[
            *_LOOPBACK_HOSTS,
            *(f"{host}:{port}" for host in _LOOPBACK_HOSTS for port in ports),
        ],
        allowed_origins=_loopback_origins(ports),
    )
    return mcp

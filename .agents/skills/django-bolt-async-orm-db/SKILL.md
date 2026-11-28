---
name: django-bolt-async-orm-db
description: High-performance async database access using Django 6.x async ORM, the schema-less Rust native query path (django_lightning.native and register_native_collection), query scalability profiling, UUID7Field, keyset pagination, PgBouncer compatibility, and zero-downtime migrations.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: database
  tags: [django, django-bolt, async-orm, postgres, pgbouncer, database, query-optimization, indexing, n-plus-one, migrations]
---

# Django-Bolt Async ORM & Database Access

## Two Complementary Database Paths

1. **Django 6.x Async ORM (`afirst`, `acreate`, `aupdate`, `adelete`, `asave`)**: Used for writes, transactions, auth checks, admin, and handlers that need full model instances or custom Python field converters.
2. **Rust-Native Query Fast Path (`django_lightning.native` and `django_lightning.collections`)**: Schema-less query execution powered by `sqlx` + `tokio` (`rust_core/crates/db_engine`). Django compiles any `QuerySet` to SQL and bind parameters; Rust runs the query on its own connection pool and writes rows straight into a JSON byte buffer without allocating Python model instances or dicts.
   - **Automatic Fallback**: If the native extension is not built, the database is not PostgreSQL or file-backed SQLite, a field uses custom Python conversion (`from_db_value` / `get_db_converters`), or a parameter/column type is unsupported, the helper transparently serves the equivalent result through the Django ORM.
   - **Transaction Semantics**: Native queries run on separate pooled connections and see **committed data only** (like a read replica). Inside `transaction.atomic()`, `fetch_json_sync` falls back to the ORM so uncommitted writes are visible; in async handlers, use the ORM directly when you must read uncommitted writes from the same transaction.

For comparing DRF, async ORM `.values()`, and the native path on your hardware, run the benchmark harness at `benchmarks/run.py` (`uv sync --group bench && uv run python benchmarks/run.py`).

## Native Fast Path Helpers

### Custom Handlers (`native_json_response`, `native_object_response`, `fetch_json`)

```python
from django_bolt import BoltAPI

from app.models import Tenant
from django_lightning.native import (
    fetch_json,
    fetch_json_sync,
    native_json_response,
    native_object_response,
)

api = BoltAPI()


@api.get("/api/tenants/public")
async def list_tenants(limit: int = 50):
    queryset = Tenant.objects.order_by("id").values("id", "name", "slug")[: max(1, min(limit, 200))]
    return await native_json_response(queryset)


@api.get("/api/tenants/by-slug/{slug}")
async def get_tenant(slug: str):
    queryset = Tenant.objects.filter(slug=slug).values("id", "name", "slug")
    return await native_object_response(queryset, not_found="Tenant not found")
```

Note:
- `fetch_json(queryset, one=False, cursor_field=None)` returns a `NativeResult(json: bytes, rows: int, cursor: bytes | None, native: bool)`.
- `fetch_json_sync(...)` provides the synchronous equivalent for management commands and sync views.
- Model querysets (without `.values()`) are normalized with sensitive columns removed (`LIGHTNING["SENSITIVE_FIELD_PATTERNS"]`); `.prefetch_related()` is not supported on the native path (select related columns with `.values("relation__field")` instead).

### One-Line Keyset Collections (`register_native_collection`)

`register_native_collection` registers a keyset-paginated `GET` endpoint (`?limit=` and `?after=`, returning `X-Next-Cursor` header or `{"items": [...], "next_cursor": ...}` with `envelope=True`). **Authorization is closed by default**: without `guards=`, it requires `[IsAuthenticated(), Requires("is_staff", True)]`.

```python
from django_bolt import BoltAPI, Request
from django_bolt.auth import IsAuthenticated

from app.auth import jwt_auth
from app.models import Tenant, User
from django_lightning.collections import register_native_collection

api = BoltAPI()


def own_tenants(request: Request) -> dict[str, int]:
    return {"members__user_id": int(request.context["user_id"])}


# Staff-only by default
register_native_collection(
    api,
    "/api/native/users",
    User,
    fields=["id", "username", "email", "is_staff", "is_active", "date_joined"],
    auth=[jwt_auth],
)

# Signed-in callers, scoped per caller
register_native_collection(
    api,
    "/api/native/tenants",
    Tenant,
    fields=["id", "name", "slug", "created_at"],
    auth=[jwt_auth],
    guards=[IsAuthenticated()],
    scope=own_tenants,
)
```

## Time-Ordered UUIDv7 Keys (`django_lightning.fields.UUID7Field`)

`UUID7Field` stores a 128-bit RFC 9562 time-ordered UUID (`uuid.uuid7` on Python 3.14+, monotonic pure-Python fallback on 3.12/3.13) so inserts append at the end of B-tree indexes instead of scattering like UUIDv4:

```python
from django.db import models

from django_lightning.fields import UUID7Field


class AuditRecord(models.Model):
    id = UUID7Field(primary_key=True)
    name = models.CharField(max_length=255)
```

## Mandatory Async ORM Patterns

Never invoke blocking sync ORM calls inside `async def` handlers:

```python
from app.models import Tenant, User

user = await User.objects.filter(username="alex").afirst()
exists = await Tenant.objects.filter(slug="acme").aexists()
count = await User.objects.filter(is_active=True).acount()

tenant = await Tenant.objects.acreate(name="Acme", slug="acme")
await Tenant.objects.filter(id=tenant.id).aupdate(name="Acme Corp")
await tenant.adelete()

async for row in User.objects.filter(is_active=True).values("id", "username")[:50]:
    _ = row["username"]
```

## Query Optimization Rules

### 1. Prevent N+1 Queries (`select_related` & `prefetch_related`)

```python
from django.db.models import Prefetch

from app.models import Tenant, TenantMember

# Single SQL JOIN for ForeignKey / OneToOne
memberships = [
    m async for m in TenantMember.objects.select_related("tenant", "user").filter(user_id=1)[:50]
]

# Batched child fetch for reverse ForeignKey / ManyToMany
tenants = [
    t
    async for t in Tenant.objects.prefetch_related(
        Prefetch(
            "members", queryset=TenantMember.objects.only("id", "tenant_id", "user_id", "role")
        )
    )[:50]
]
```

### 2. Prevent Column Overfetching (`.only()`, `.defer()`, `.values()`)

```python
# Select only needed columns
users = [u async for u in User.objects.only("id", "username", "email").filter(is_active=True)[:100]]

# Defer large text/blob fields
users_light = [u async for u in User.objects.defer("bio").filter(is_active=True)[:100]]

# Skip model instantiation entirely
user_rows = [row async for row in User.objects.filter(is_active=True).values("id", "email")[:100]]
```

### 3. Indexing Guidelines

- Index filter, join, and sort columns via `db_index=True`, `models.Index`, or `models.UniqueConstraint` (avoid redundant `Index` when a `UniqueConstraint` / `unique_together` already creates the composite index, as noted on `TenantMember` in `app/models.py`).
- For JSONB or trigram wildcard searches on PostgreSQL, use `GinIndex` and `OpClass("col", name="gin_trgm_ops")`.
- For adding indexes to large PostgreSQL tables in production, use `AddIndexConcurrently` in a migration with `atomic = False`.

### 4. Subqueries (`Exists` / `Subquery`)

Avoid materializing large ID lists for `id__in=[...]`; use `Exists` or `Subquery` instead:

```python
from django.db.models import Exists, OuterRef

from app.models import TenantMember, User

owners = TenantMember.objects.filter(user_id=OuterRef("pk"), role=TenantMember.ROLE_OWNER)
owner_users = [
    u async for u in User.objects.annotate(is_owner=Exists(owners)).filter(is_owner=True)[:50]
]
```

### 5. Scalability Profiling (`django_lightning.profiling`)

On small test tables, database planners pick `Seq Scan` even when an index exists. `assert_scalable_query` runs PostgreSQL `EXPLAIN (FORMAT JSON)` inside a rolled-back transaction with `SET LOCAL enable_seqscan = OFF` (or SQLite `EXPLAIN QUERY PLAN`) to detect unindexed scans, unindexed sorts, and unindexed nested loops:

```python
import pytest

from app.models import User
from django_lightning.profiling import assert_scalable_query


@pytest.mark.django_db(transaction=True)
async def test_user_lookup_is_indexed():
    queryset = User.objects.filter(id=1).order_by("id")
    report = await assert_scalable_query(queryset)
    assert report.is_scalable is True
```

## Keyset Pagination & Large-Table Processing (`django_lightning.pagination`)

Avoid SQL `OFFSET` on large tables. Use keyset pagination (`id > last_pk`) or `akeyset_chunker`:

```python
from app.models import User
from django_lightning.pagination import akeyset_chunker


async def process_active_users() -> None:
    qs = User.objects.filter(is_active=True)
    async for chunk in akeyset_chunker(qs, chunk_size=2000, fields=("id", "email")):
        for row in chunk:
            _ = (row["id"], row["email"])
```

## Connection Pooling & PgBouncer Compatibility

In `config/settings.py`:
- Async ORM calls run on worker threads, so persistent per-thread connections (`CONN_MAX_AGE > 0` without a pool) exhaust PostgreSQL connection limits (`manage.py check` flags `django_lightning.W002`; combining `OPTIONS['pool']` with `CONN_MAX_AGE != 0` fails with `django_lightning.E002`).
- Use `conn_max_age=0` with `OPTIONS["pool"]` (`psycopg` pool, sized by `DB_POOL_MIN_SIZE` / `DB_POOL_MAX_SIZE`), plus `LIGHTNING["NATIVE_MAX_CONNECTIONS"]` (`NATIVE_DB_MAX_CONNECTIONS`) for the native pool. Total PostgreSQL connections per replica are roughly `WEB_CONCURRENCY * (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS) + worker_connections`.
- **PgBouncer Transaction Mode (`DB_USE_PGBOUNCER=1`)**: Sets `DATABASES["default"]["DISABLE_SERVER_SIDE_CURSORS"] = True` (a top-level key on the database dict, not inside `OPTIONS`), omits the in-process `psycopg` pool, and sets `LIGHTNING["NATIVE_PREPARED_STATEMENTS"] = False`. Use `akeyset_chunker` or wrap `aiterator()` in `async with transaction.aatomic():` so server-side cursors are never split across pooled connections.

See `django_lightning/conf.py` for all `LIGHTNING` settings keys (`NATIVE_ENABLED`, `NATIVE_MAX_CONNECTIONS`, `NATIVE_ACQUIRE_TIMEOUT_MS`, `NATIVE_QUERY_TIMEOUT_MS`, `NATIVE_STATEMENT_TIMEOUT_MS`, `NATIVE_PREPARED_STATEMENTS`, `SENSITIVE_FIELD_PATTERNS`, `LATENCY_BUDGET_MS`, `WORKER_QUEUE`).

## Response Caching (`django_lightning.cache`)

`@cache_response(ttl=60, key_prefix="...", vary_on_user=True, raw=False)` caches `msgspec`-encoded JSON in Django's cache backend, deduplicates concurrent in-flight misses per key in the process, and degrades gracefully if the cache backend is unreachable. Invalidate keys with `await ainvalidate_cache_key(key)`.

## Triggering Async Migrations in Schema Migrations

```python
from django.db import migrations, models

from django_lightning.async_migrations import RunAsyncMigration


class Migration(migrations.Migration):
    atomic = False  # Required for RunAsyncMigration and AddIndexConcurrently

    dependencies = [
        ("django_lightning", "0001_initial"),
    ]

    operations = [
        migrations.AddIndex(
            model_name="user",
            index=models.Index(fields=["created_at"], name="user_created_at_idx"),
        ),
        RunAsyncMigration("0001_example_backfill", sync=False),
    ]
```

## Standard Django Apps & Rust Struct Codegen

Create new apps with `uv run manage.py startapp <app_name>` and add them to `INSTALLED_APPS` in `config/settings.py`. Standard `makemigrations` / `migrate`, `manage.py generate_resource <app_label>.<ModelName>`, `manage.py generate_rust_models` (writes `rust_core/crates/app_models/src/models.rs`), and MCP `inspect_db_schema` discover models from all installed apps automatically.

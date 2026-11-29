# Adopting django-lightning in an existing Django project

This guide moves a running Django project onto django-bolt and django-lightning
without a rewrite. The approach is incremental: on day one the whole application
is served by the new server with every existing view, Django REST Framework
endpoint and the admin behaving exactly as before. After that you port the
endpoints that matter, one at a time, and measure each one.

Nothing here requires changing your models, migrations, settings layout, or
authentication. Every step is reversible: remove `api.py` and go back to your
previous server command.

## Requirements

| | |
| :-- | :-- |
| Python | 3.12 or newer |
| Django | 6.1.3 or newer |
| Database | Any Django backend. The native query engine supports PostgreSQL and SQLite; on other backends the same helpers serve through the ORM. |
| Toolchain | A Rust toolchain to compile the query engine, or none with `--no-rust`. |

## 1. Install

Install the `create-django-bolt` binary (see the README), then run this in the
directory that contains `manage.py`:

```bash
create-django-bolt adopt
```

It writes one directory, `vendor/django-lightning/`, holding the
`django_lightning` package, its Rust query engine and a `pyproject.toml` that
makes the directory installable. Nothing else in your project changes. Commit
the directory with your code and install it as a local dependency:

```bash
uv add ./vendor/django-lightning        # uv
pip install ./vendor/django-lightning   # pip: also add the path to your requirements file
poetry add ./vendor/django-lightning    # Poetry
```

`django-bolt` and `msgspec` are installed with it. Installing compiles the Rust
engine, which needs a Rust toolchain (`rustup`) wherever your project is built,
including your Docker image's build stage.

| Option | Effect |
| :-- | :-- |
| `--no-rust` | Leaves the Rust engine out. Needs no toolchain; every native helper serves through the ORM. |
| `--dest DIR` | Places the package somewhere other than `vendor/django-lightning`. |
| `--force` | Replaces an existing copy. This is how you update: run it with a newer `create-django-bolt`, reinstall, and run `migrate`. |

`manage.py lightning_doctor` tells you whether the native engine is active.

Add both apps:

```python
INSTALLED_APPS = [
    # ... your apps ...
    "django_bolt",
    "django_lightning",
]
```

```bash
python manage.py migrate   # one table: django_lightning_asyncmigration
```

## 2. Check readiness

```bash
python manage.py lightning_doctor
```

The report covers the Django version, whether the native engine is active, which
databases it can serve, connection-pool settings that misbehave under async
handlers, how many URL patterns you have by kind (sync, async, DRF, admin),
sync-only middleware, and model fields that need the ORM path. It only reads
configuration. Add `--strict` in CI to fail on anything marked FAIL, or `--json`
for tooling.

## 3. Put django-bolt in front of the existing URLconf

```bash
python manage.py lightning_init
```

This writes `api.py` next to your settings module:

```python
from django_bolt import BoltAPI
from django_lightning.health import register_health_routes

api = BoltAPI()
register_health_routes(api)  # /health/live, /health/ready, /health

# Everything else is handled by the existing Django URLconf, unchanged.
api.mount_django("/")
```

Requests are matched against django-bolt routes first. Anything that does not
match falls through to Django's own handler, with your `ROOT_URLCONF` and all of
`settings.MIDDLEWARE` (sessions, CSRF, authentication) applied as usual.

## 4. Serve it

```bash
python manage.py runbolt --dev            # development, auto-reload
python manage.py runbolt --host 0.0.0.0 --port 8000 --processes 4   # production
```

`runbolt` replaces gunicorn/uvicorn/daphne for this project. Run your existing
test suite and smoke tests against it before changing anything else. At this
point the application behaves as before; unported views are not faster yet.

Replace DB-touching liveness probes with `/health/live` (no dependencies) and use
`/health/ready` for readiness, so a database blip drains instances instead of
restarting all of them.

## Optional: the new admin interface

The admin keeps working unchanged after step 4. To replace its pages with
Lightning Admin (same `ModelAdmin` classes, permissions and URLs), change the
admin line of your URL configuration:

```python
from django_lightning import admin_ui

urlpatterns = [
    path("admin/", admin_ui.site.urls),  # was: admin.site.urls
]
```

Details and the opt-outs are in [ADMIN.md](ADMIN.md).

## 5. Port endpoints, hottest first

Use your request logs or APM to pick the endpoints that carry the load. For each
one, add a django-bolt handler at a new path, compare its output with the old
endpoint, switch clients (or the route) over, then delete the old view.

### Read endpoints: hand the queryset to the native engine

```python
from django_lightning.native import native_json_response, native_object_response


@api.get("/api/v2/orders")
async def list_orders(request, status: str = "open", limit: int = 50):
    queryset = (
        Order.objects.filter(owner_id=request.context["user_id"], status=status)
        .order_by("-placed_at")
        .values("id", "total", "status", "placed_at", "customer__name")
    )
    return await native_json_response(queryset[: min(limit, 200)])


@api.get("/api/v2/orders/{order_id}")
async def get_order(request, order_id: int):
    queryset = Order.objects.filter(pk=order_id, owner_id=request.context["user_id"])
    return await native_object_response(queryset.values("id", "total", "status"))
```

Django still compiles the SQL, so filters, joins, annotations, ordering and
slicing are whatever your queryset says. The query then runs on the extension's
own connection pool and rows are written straight to JSON bytes: no model
instances, no serializer objects, no Python JSON encoding, and no worker thread
held while the database works.

What to know:

- **Output format.** Decimals are JSON strings (`"19.99"`), datetimes are ISO 8601
  (`"2026-07-27T12:00:00Z"`, microseconds when present), UUIDs are hyphenated
  strings, `JSONField` values are embedded as JSON, binary data is base64. This is
  what DRF and msgspec produce for the same types, so most clients see no change.
  Compare one response against the old endpoint before switching.
- **Model querysets.** Passing `Order.objects.filter(...)` without `.values()`
  serializes the columns the queryset would load (`only()`/`defer()` are honoured)
  minus any column whose name looks like a credential (`password`, `token`,
  `secret`, ...; see `LIGHTNING["SENSITIVE_FIELD_PATTERNS"]`). Prefer an explicit
  `.values(...)` list for anything public: it documents the contract and a new
  model column is not exposed by accident.
- **Automatic fallback.** If a query uses something the engine does not handle (a
  custom field with `from_db_value`, an exotic column or parameter type, a
  backend other than PostgreSQL/SQLite), the same queryset is served by the ORM
  and the response is equivalent. You do not need to know in advance.
- **Committed data only.** Native queries use their own connections, like a read
  replica would. They do not see writes made earlier in a still-open transaction.
  Inside `transaction.atomic()` use the ORM, or `fetch_json_sync`, which detects
  the transaction and uses the ORM itself.
- **No session state.** For the same reason, anything your project sets on
  Django's connection per request is absent on native connections: a
  schema-per-tenant `search_path`, `SET ROLE`, or session variables used by
  row-level-security policies. If you rely on any of those for isolation, keep
  those queries on the ORM (or set `LIGHTNING["NATIVE_ENABLED"] = False`) and
  express the scoping in the queryset instead.
- **Authorization is yours.** The engine runs the queryset you give it. Scope the
  queryset to the caller exactly as you would in a DRF `get_queryset()`.

### A whole CRUD resource from a model

```bash
python manage.py generate_resource shop.Order
```

writes `shop/schemas/order.py`, `shop/routes/order.py` and a test module: typed
create/update/output structs derived from the model (length limits included),
keyset-paginated list, retrieve, create, partial update and delete. Every
generated route requires an authenticated caller; add ownership or tenant
filtering before exposing per-user data. The files are plain code you own.

### One-line list endpoints

```python
from django_lightning.collections import register_native_collection

register_native_collection(
    api,
    "/api/v2/invoices",
    Invoice,
    fields=["id", "number", "total", "issued_at"],
    guards=[IsAuthenticated()],
    scope=lambda request: {"account_id": request.context["account_id"]},
)
```

Collections are **staff-only unless you pass `guards`**, and `scope` restricts
rows per caller. Guards are evaluated from the token's claims, which are as old
as the token; pass `authorize=` (a callable that may raise `HTTPException`) when
the decision must reflect the database right now, such as "is still staff". Paging is by primary key (`?limit=50&after=<last id>`), so cost
does not grow with page depth.

### Writes

Port writes as ordinary async handlers using the async ORM (`acreate`, `asave`,
`aupdate`, `adelete`) with `msgspec.Struct` or `django_bolt.serializers.Serializer`
request schemas. Wrap multi-statement writes in a sync function with
`transaction.atomic()` called through `sync_to_async`.

## Mapping from Django REST Framework

| DRF | Here |
| :-- | :-- |
| `ModelSerializer` (output) | `.values(...)` + `native_json_response`, or a `msgspec.Struct` |
| `Serializer` (input validation) | `msgspec.Struct` with `Annotated[..., msgspec.Meta(...)]`, or `django_bolt.serializers.Serializer` for custom validators |
| `get_queryset()` | The queryset you build in the handler, scoped to the caller |
| `permission_classes` | `guards=[IsAuthenticated()]`, `Requires("is_staff", True)`, or a dependency that raises `HTTPException(403)` for database-backed rules |
| `authentication_classes` | `settings.BOLT_AUTHENTICATION_CLASSES`: `SessionAuthentication()` to reuse Django logins, `JWTAuthentication(...)` for tokens (verified in Rust) |
| `PageNumberPagination` | Keyset pagination (`register_native_collection`, or `filter(pk__gt=after)[:limit]`). django-bolt also ships offset paginators if clients depend on page numbers. |
| Throttling | `@rate_limit(rps=..., burst=..., key="ip")` (evaluated in Rust). Behind a proxy set `BOLT_TRUSTED_PROXIES`. |
| `APITestCase` | `django_bolt.testing.TestClient(api)` with pytest |

Sessions keep working: with `SessionAuthentication()` a browser logged in through
your existing Django login is authenticated on django-bolt routes too.

## Database connections

Three settings interact, and getting them wrong shows up as "too many
connections" under load:

1. **Django's connections.** With async handlers, use psycopg's pool
   (`OPTIONS={"pool": {...}}`, `CONN_MAX_AGE=0`) or PgBouncer. Persistent
   per-thread connections (`CONN_MAX_AGE > 0`) accumulate across worker threads.
   `manage.py check` reports this as `django_lightning.W002`.
2. **The native pool.** `LIGHTNING["NATIVE_MAX_CONNECTIONS"]` (default 8) per
   server process, per database, in addition to Django's.
3. **Processes and replicas.** Total connections are roughly
   `replicas x processes x (Django pool max + native max)` plus workers. Keep that
   below PostgreSQL's `max_connections`.

Behind PgBouncer in transaction mode set
`LIGHTNING["NATIVE_PREPARED_STATEMENTS"] = False` unless your PgBouncer tracks
prepared statements (1.21+ with `max_prepared_statements`).

TLS settings in `DATABASES[...]["OPTIONS"]` (`sslmode`, `sslrootcert`, `sslcert`,
`sslkey`) are passed through to the native pool.

## Testing

- Native queries see committed data only, so tests that exercise them need real
  commits: `@pytest.mark.django_db(transaction=True)` or `TransactionTestCase`.
- The native pool keeps connections to the test database open. With
  pytest-django, add `from django_lightning.testing import django_db_setup` to
  your root `conftest.py` so pools are closed before the database is dropped.
- SQLite's default in-memory test database is private to the Python process. The
  engine falls back to the ORM there; to exercise the native path on SQLite, give
  the test database a file name (`DATABASES["default"]["TEST"]["NAME"]`).

## Background data migrations (optional)

Long backfills do not belong in `manage.py migrate` during a deploy. Define them
in `<app>/async_migrations/`, register them from a schema migration with
`RunAsyncMigration("name")`, and run them with `manage.py async_migrate` or a SAQ
worker (`django_lightning.worker.worker_settings`). Progress is checkpointed per
batch; an interrupted run resumes, and a crashed worker's run is taken over once
its heartbeat goes stale.

## Rollout checklist

- [ ] `lightning_doctor --strict` passes in CI.
- [ ] Existing test suite passes under `runbolt` with `api.mount_django("/")`.
- [ ] Liveness probe points at `/health/live`, readiness at `/health/ready`.
- [ ] Connection budget computed for the production replica and process counts.
- [ ] `BOLT_TRUSTED_PROXIES` set if you rate limit behind a proxy.
- [ ] Each ported endpoint: output compared with the old one, authorization
      tested (other users' rows are not returned), then the old view removed.
- [ ] `manage.py check --deploy` clean.

## Known limitations

- **macOS, SQLite, more than one server process.** Forked worker processes crash
  inside Apple's system SQLite once the parent process has opened the database.
  Use a single process for local SQLite work on macOS (the `--dev` default), or
  PostgreSQL. Linux is not affected.
- **Unported views are not faster.** `mount_django` serves them through Django's
  regular request handling. The gain comes from porting.
- **Result sets are buffered.** A native response is built in memory before it is
  sent; page your queries. For multi-megabyte exports use a streaming response.
- **Served by the ORM fallback today:** `DurationField`, PostgreSQL range, hstore,
  interval and MAC-address types, multi-dimensional arrays, any custom field that
  converts values in Python, IP-address *filters* on PostgreSQL, `DISTINCT`
  queries ordered by an unselected column, queries with more than 65,535 bind
  parameters, and PostgreSQL projects running with `USE_TZ = False`. On SQLite,
  additionally: date/time extraction and truncation, regex lookups, JSON key
  transforms and computed decimals.
- **A timed-out native query** is cancelled by the server one second after the
  client deadline (`NATIVE_QUERY_TIMEOUT_MS`, default 30 s). Behind a
  transaction-mode pooler that server-side timeout is not sent; configure a
  statement timeout on the pooler or the database role instead.
- **No prebuilt package.** The Rust engine is compiled when your project
  installs the vendored copy, so builds need a Rust toolchain unless you adopted
  with `--no-rust`.

# django-lightning

A toolkit and starter project for Django applications that have outgrown their
request path. It runs on [django-bolt](https://github.com/dj-bolt/django-bolt)
(a Rust HTTP server for Django) and adds a Rust-native query engine: hand it a
Django queryset and the database round trip and JSON encoding happen in Rust,
with the ORM as an automatic fallback.

You keep Django: models, migrations, the admin, the ORM for writes, your existing
views. You change the endpoints that carry the load, one at a time.

```python
from django_lightning.native import native_json_response


@api.get("/api/orders")
async def orders(request, status: str = "open"):
    queryset = Order.objects.filter(owner_id=request.context["user_id"], status=status)
    return await native_json_response(queryset.values("id", "total", "placed_at")[:100])
```

The repository contains two things:

- **`django_lightning/`**: a Django app (the query engine, a Material Design 3
  interface for the Django admin, health checks, typed settings, async data
  migrations, caching, query-plan assertions, adoption tooling).
  `create-django-bolt adopt` adds it to any Django 6.1 project.
- **A starter project** (`app/`, `config/`, deployment files) that uses it, with
  authentication, multi-tenancy, background workers, Docker, Kubernetes and Fly.io
  configuration. `create-django-bolt new` scaffolds a project from it.

## Contents

- [Performance](#performance)
- [Adopt it in an existing Django project](#adopt-it-in-an-existing-django-project)
- [Start a new project](#start-a-new-project)
- [Run it locally](#run-it-locally)
- [The native query engine](#the-native-query-engine)
- [Lightning Admin](#lightning-admin)
- [What the starter includes](#what-the-starter-includes)
- [Security](#security)
- [Configuration](#configuration)
- [Development](#development)
- [Deployment](#deployment)
- [Limitations](#limitations)

## Performance

Measured with the harness in `benchmarks/` on one machine: the same 10,000-row
table and the same JSON response served three ways. "DRF view" is an ordinary
Django REST Framework `ListAPIView`/`RetrieveAPIView` running unchanged behind
`api.mount_django("/")`, i.e. what an endpoint costs before it is ported.

| Scenario | Code path | Response | Requests/s | p50 | p99 | vs DRF |
| :-- | :-- | --: | --: | --: | --: | --: |
| No database (server baseline) | django-bolt handler | 27 B | 42,676 | 1.49 ms | 1.73 ms | - |
| Page of 20 rows | DRF view (unchanged, Django fallback) | 9,288 B | 360 | 171.29 ms | 285.42 ms | 1.0x |
| Page of 20 rows | django-bolt + ORM `.values()` | 9,288 B | 1,890 | 33.78 ms | 55.53 ms | 5.3x |
| Page of 20 rows | django-bolt + native engine | 9,288 B | 2,645 | 23.86 ms | 35.25 ms | 7.4x |
| Page of 100 rows | DRF view (unchanged, Django fallback) | 46,819 B | 205 | 301.01 ms | 506.27 ms | 1.0x |
| Page of 100 rows | django-bolt + ORM `.values()` | 46,819 B | 1,215 | 53.38 ms | 83.17 ms | 5.9x |
| Page of 100 rows | django-bolt + native engine | 46,819 B | 1,954 | 32.10 ms | 47.09 ms | 9.5x |
| Single row by primary key | DRF view (unchanged, Django fallback) | 481 B | 442 | 140.84 ms | 240.02 ms | 1.0x |
| Single row by primary key | django-bolt + ORM `.values()` | 481 B | 1,945 | 29.48 ms | 67.97 ms | 4.4x |
| Single row by primary key | django-bolt + native engine | 481 B | 3,414 | 17.20 ms | 34.49 ms | 7.7x |

Conditions: Apple M2 Max (12 cores), macOS, Python 3.13.5, Django 6.1.3,
django-bolt 0.13.0, PostgreSQL 18 in a local container, one server process,
`DEBUG` off, 64 connections, 10 s measured after a 3 s warmup, load generator
(oha) on the same host. Default pool sizes (4 ORM threads, 8 native connections).
On SQLite the same run gives 1,186 / 1,649 requests/s (ORM / native) for the
100-row page and 2,982 / 4,606 for the single row.

What the numbers say:

- Porting a DRF endpoint to a django-bolt handler is the big step (4-6x here);
  the native engine adds another 1.4-1.8x on top by removing per-row Python
  objects, Python JSON encoding and the worker-thread hop.
- For small responses, more than half of the remaining time is Django building
  and compiling the queryset, which the engine does not change.
- The no-database route shows the server's own ceiling per process. Database
  endpoints are bounded by the database round trip and the connection pools long
  before that.

Reproduce it on your own hardware:

```bash
uv sync --group bench
DATABASE_URL=postgres://user:pass@localhost:5432/bench \
  uv run python benchmarks/run.py --processes 1
```

On Linux, raise `--processes` to the number of cores you want to use. On macOS
keep it at 1: django-bolt's multi-process mode does not spread connections
across processes there, and throughput drops instead of scaling.

`benchmarks/run.py` seeds a table, starts the server with `DEBUG` off, warms up,
measures each endpoint with [oha](https://github.com/hatoo/oha), checks that every
response was HTTP 200, and prints the table above together with the hardware,
versions and parameters. `scripts/bench.sh` does the same for a single URL of a
server you are already running.

How to read benchmark numbers, including these: they compare code paths on one
machine with the load generator on the same host. They are not a capacity
figure for your application. An endpoint with no database work says little about
one with three queries; measure your own endpoints before and after porting.

<!-- >>> template-only -->
## Install

Everything starts from one binary, `create-django-bolt`. It creates new projects
and adds django-lightning to existing ones.

```bash
# Verifies the download against the checksums published with each release
curl --proto '=https' --tlsv1.2 -fsSL \
  https://raw.githubusercontent.com/bmartel/django-lightning/main/scripts/install-cli.sh | sh
```

Or, with a Rust toolchain: `cargo install create-django-bolt`.

## Start a new project

```bash
create-django-bolt new my-api
cd my-api
cp .env.example .env
uv sync
uv run manage.py migrate
uv run manage.py runbolt --dev
```

`--no-rust` scaffolds without the Rust workspace; the project then runs entirely
on the ORM code paths and needs no Rust toolchain.

## Add it to an existing Django project

From the directory that contains `manage.py`:

```bash
create-django-bolt adopt
```

This places a self-contained copy of the `django_lightning` package, with its
Rust query engine, in `vendor/django-lightning/`. Nothing else in the project is
touched. Install it as a local dependency and switch it on:

```bash
uv add ./vendor/django-lightning    # or: pip install / poetry add / pipenv install
```

```python
INSTALLED_APPS += ["django_bolt", "django_lightning"]
```

```bash
python manage.py migrate
python manage.py lightning_doctor   # readiness report
python manage.py lightning_init     # writes api.py: django-bolt in front of your URLconf
python manage.py runbolt --dev
```

Installing compiles the Rust engine, so the machine or image that builds your
project needs a Rust toolchain. `create-django-bolt adopt --no-rust` leaves the
engine out: the same helpers then serve through the ORM. To move to a newer
version later, run `create-django-bolt adopt --force` and reinstall.

After `lightning_init`, every existing view, Django REST Framework endpoint and
the admin is served unchanged through `api.mount_django("/")`. From there, port
endpoints individually: `native_json_response(queryset)` for reads,
`manage.py generate_resource app.Model` for a typed CRUD API generated from a
model.

The full procedure, the DRF mapping table, connection sizing and the testing
notes are in **[docs/MIGRATING.md](docs/MIGRATING.md)**.

<!-- <<< template-only -->
## Run it locally

<!-- >>> template-only -->
Clone the repository first:
`git clone https://github.com/bmartel/django-lightning.git && cd django-lightning`

<!-- <<< template-only -->
```bash
cp .env.example .env     # DEBUG=1; a development SECRET_KEY is generated and kept locally
uv sync                  # installs dependencies and builds the Rust extension
uv run manage.py migrate
uv run manage.py runbolt --dev
```

| URL | |
| :-- | :-- |
| `http://localhost:8000/docs` | Interactive API reference (DEBUG only) |
| `http://localhost:8000/health/live`, `/health/ready` | Liveness and readiness probes |
| `http://localhost:8000/admin/` | [Lightning Admin](#lightning-admin) (`uv run manage.py createsuperuser`) |
| `http://localhost:8000/mcp` | Developer MCP server (DEBUG only, loopback only) |

## The native query engine

`django_lightning.native` takes a queryset, lets Django compile it to SQL, and
executes it on a Tokio runtime inside the process:

| | ORM handler | Native engine |
| :-- | :-- | :-- |
| SQL | Django compiler | Django compiler (same SQL) |
| Database I/O | Worker thread, GIL-bound driver | Async, on the extension's own pool |
| Row handling | Python objects per row and column | Written directly into a JSON byte buffer |
| JSON encoding | Python-side encoder | None; the buffer is the response body |
| Event loop | Thread hop per query | Awaited directly, no thread occupied |

There is no code generation and nothing to rebuild when a model changes: column
types are read from the queryset at call time, so it works with any model in any
app.

```python
from django_lightning.native import fetch_json, native_json_response, native_object_response

await native_json_response(Product.objects.filter(category=c).values("id", "name")[:50])
await native_object_response(Product.objects.filter(pk=pk).values("id", "name"))  # 404 if absent
result = await fetch_json(queryset, cursor_field="id")  # bytes, row count, cursor
```

Guarantees, each covered by tests that run the same querysets through both paths
on SQLite and PostgreSQL and compare the results:

- **Equivalent output.** Decimals as strings, ISO 8601 timestamps, hyphenated
  UUIDs, embedded JSON, base64 for binary: what the ORM path produces.
- **Automatic fallback.** Unsupported column or parameter types, custom fields
  that convert values in Python, and other database backends are served by the
  ORM. Missing extension: same.
- **Parameters are always bound**, never interpolated into SQL.
- **Read-only.** On SQLite the pool opens the file read-only. The engine only
  ever receives SQL compiled from a queryset.
- **Sensitive columns** (`password`, `token`, `secret`, ...) are dropped from
  model querysets unless you name them explicitly.

Three things differ from the ORM and are worth knowing. Native queries use
separate connections, so they see committed data only and do not inherit session
state set on Django's connection (a per-tenant `search_path`, `SET ROLE`,
row-level-security variables). And a result set is buffered before it is sent,
so slice your querysets.

`register_native_collection(api, path, Model, ...)` builds a keyset-paginated
list endpoint in one call. It is staff-only unless you pass guards, takes a
`scope` callable for per-caller row filtering, and an `authorize` callable for
decisions that must reflect current database state rather than token claims.

### Your own Rust

The Rust workspace in `rust_core/` is yours to extend. Put CPU-bound logic in a
domain crate, expose it from `rust_core_pyo3`, and call it without blocking the
event loop:

```rust
#[pyfunction]
fn score_batch(py: Python<'_>, values: Vec<f64>) -> Vec<f64> {
    py.detach(|| my_domain::score(&values))   // GIL released while Rust runs
}
```

```python
from django_lightning import _native
from django_lightning.native import native_async

score_batch = native_async(_native.score_batch)  # awaitable, type hints preserved
```

`manage.py generate_rust_models` mirrors your Django models as typed
`sqlx::FromRow` structs in `rust_core/crates/app_models` for writing your own
compile-time-checked queries (`--check` fails CI when they drift from the models).

## Lightning Admin

`django_lightning.admin_ui` replaces the pages of the Django admin with a
Material Design 3 interface. Your `ModelAdmin` classes, permissions, forms,
validation, actions, filters, inlines and log entries stay as they are; one line
of the URL configuration changes:

```python
from django_lightning import admin_ui

urlpatterns = [
    path("admin/", admin_ui.site.urls),  # was: admin.site.urls
]
```

<!-- >>> template-only -->
![Lightning Admin home dashboard with pinned ECharts, 30-day activity, model counts, and recent actions](docs/images/admin/dashboard.png)

| Dark theme | Changelist & Insights charts |
| :--: | :--: |
| ![Lightning Admin dark theme](docs/images/admin/dashboard-dark.png) | ![Changelist with filter chips, date hierarchy, and live Insights charts](docs/images/admin/changelist-insights.png) |
| **Change form & outline** | **Pickers, collapsed fieldsets & inlines** |
| ![Change form with two-track fieldsets, relation lookup, and On this page outline](docs/images/admin/changeform.png) | ![Date and time pickers, collapsed fieldset, and inline formsets](docs/images/admin/changeform-inlines.png) |
| **Inline list editing (`list_editable`)** | **Global search (`/` or `⌘K`)** |
| ![Products changelist with inline list_editable inputs and switches](docs/images/admin/products-editable.png) | ![Global search grouping results across models](docs/images/admin/global-search.png) |

Try the live showcase project locally with `just demo-admin` (see
**[examples/admin_demo/README.md](examples/admin_demo/README.md)**).

<!-- <<< template-only -->
- **Same admin underneath.** Each request runs the `ModelAdmin` view the stock
  admin would have run, so `get_queryset`, `has_*_permission`, `save_model` and
  form validation apply unchanged. URL names (`admin:app_model_change`) keep
  working.
- **Built with [Alacris](https://github.com/bmartel/alacris)** web components
  and signals, shipped as static files of the package: no Node toolchain, no
  CDN, no inline scripts. It runs under `default-src 'self'`.
- **Faster to use.** Navigation, search, filters and paging update in place. The
  search bar (`/`) opens any model or searches objects across all of them.
  A foreign key to a large table becomes a search-as-you-type lookup instead of
  a select box holding every row.
- **Material Design 3 throughout**: window, pane and navigation-drawer layout,
  Google Sans Flex served from the package, light and dark schemes from one
  seed colour. Keyboard reachable, focus managed on navigation, usable on a
  phone.
- **Charts.** Apache ECharts is built in. Declare
  `lightning_charts = (charts.TimeSeries("created_at"), charts.Breakdown("status"))`
  on a `ModelAdmin` and its list page gets an Insights panel that follows the
  active filters; `dashboard=True` pins a chart to the home page, next to model
  counts and recent activity. Results are cached, cleared whenever something is
  saved through the admin, and the cache durations are set from the admin's own
  Settings page.
- **Nothing is lost.** Custom admin views, and any `ModelAdmin` marked
  `lightning_admin = False`, are served by the stock admin at the same URLs.

Theme it with one colour: `LIGHTNING = {"ADMIN_THEME": {"seed": "#0b57d0"}}`.
Supported options, security notes and limitations are in
**[docs/ADMIN.md](docs/ADMIN.md)**.

## What the starter includes

- **Authentication.** Access tokens verified in Rust by django-bolt (signature,
  expiry, issuer, audience) with a signing key separate from `SECRET_KEY`;
  refresh tokens that are revoked by a password change or deactivation; API keys
  stored as keyed hashes and resolved with one indexed query; Argon2id password
  hashing; rate-limited login, sign-up and refresh endpoints.
- **Multi-tenancy.** `Tenant`/`TenantMember` models and a membership dependency
  that does not reveal whether another tenant exists.
- **Health checks.** `/health/live` (no dependencies) and `/health/ready`
  (database and cache, HTTP 503 when not ready).
- **Typed settings.** Environment variables parsed into a `msgspec.Struct`, with
  production rules enforced at startup (see [Security](#security)).
- **Background jobs.** SAQ workers on Redis with database-connection hygiene
  around every job.
- **Two-phase data migrations.** Schema changes ship with the deploy; backfills
  run afterwards in resumable batches with a heartbeat, so a crashed worker's run
  is picked up by another.
- **Query-plan assertions.** `assert_scalable_query(queryset)` fails a test when
  a query has no index path, even on a tiny test table.
- **Response caching** with stampede protection and per-caller keys (by user, or
  by credential for API keys and sessions; `vary_headers` for tenant headers).
- **UUIDv7 primary keys** (`UUID7Field`).
- **Developer MCP server** for AI tooling: schema, query plans, migration status.
- **Deployment files**: hardened Dockerfile, Compose with Caddy and automatic
  TLS, Kubernetes manifests, Fly.io, and CI with security scanning.

## Security

Defaults that are enforced in code rather than left to documentation:

- `DEBUG` is off unless explicitly enabled. With it off the application refuses
  to start without a strong `SECRET_KEY` (placeholders from docs and scaffolding
  are rejected), without `DATABASE_URL`, or with `*` in `ALLOWED_HOSTS`.
- API tokens are signed with a key derived separately from `SECRET_KEY`, carry
  issuer and audience, and are short-lived (15 minutes by default).
- Native collection endpoints are closed unless opened deliberately, and never
  return credential columns by default.
- The developer MCP server is opt-in (`ENABLE_MCP_SERVER=1`), only mounts in debug
  mode, only answers loopback hosts and origins, never executes SQL (it plans a single read-only statement and
  rolls back), and only enqueues allow-listed jobs.
- Every signing key is held to the same strength rules as `SECRET_KEY`.
- A bug in the Rust engine cannot take the server down: panics are contained and
  the request is served by the ORM instead.
- Client-supplied request IDs are validated before being echoed.
- The container image runs as a fixed non-root UID on a read-only root
  filesystem with all capabilities dropped; Kubernetes manifests apply the
  restricted Pod Security profile and default-deny network policies.

CI runs: ruff (including its security rules), mypy, pip-audit, cargo-audit,
gitleaks, hadolint, Trivy (filesystem, configuration and image), kube-linter,
kubeconform, zizmor, dependency review and OSSF Scorecard. Every GitHub Action
is pinned to a commit SHA. Run the local subset with `just audit`. CodeQL runs
through GitHub's default code scanning setup, which is a repository setting
rather than a workflow.

Report vulnerabilities privately as described in [SECURITY.md](SECURITY.md).

## Configuration

All settings are environment variables (or `.env` in development), declared with
types in `app/config.py`. The important ones:

| Variable | Default | |
| :-- | :-- | :-- |
| `DEBUG` | `0` | Never enable in production. |
| `SECRET_KEY` | none | Required when `DEBUG=0`; at least 32 characters. |
| `DATABASE_URL` | SQLite file in development | Required when `DEBUG=0`. |
| `ALLOWED_HOSTS` | loopback in development | Comma-separated; `*` is rejected in production. |
| `DB_POOL_MAX_SIZE` | `8` | Django connections per server process. |
| `NATIVE_DB_MAX_CONNECTIONS` | `8` | Native engine connections per server process. |
| `DB_USE_PGBOUNCER` | `0` | Set behind PgBouncer in transaction mode. |
| `REDIS_URL`, `USE_REDIS_CACHE` | local Redis, off | Queue and shared cache. |
| `JWT_ACCESS_TTL_SECONDS` | `900` | Access token lifetime. |
| `ALLOW_REGISTRATION` | `1` | Turn off for invite-only deployments. |
| `TRUSTED_PROXIES` | empty | Proxies whose `X-Forwarded-For` is believed (rate limiting). |
| `LOG_FORMAT` | `text` | `json` for one JSON object per line. |
| `WEB_CONCURRENCY` | `4` | Server processes in the container image. |

Size database connections for the whole deployment: total connections are about
`replicas x processes x (DB_POOL_MAX_SIZE + NATIVE_DB_MAX_CONNECTIONS)` plus
workers, and must stay below PostgreSQL's `max_connections`.

Library options go in a `LIGHTNING = {...}` dict in Django settings; see
`django_lightning/conf.py` for the full list.

## Development

The project uses `uv` for everything Python and `just` as the task runner.

```bash
just install        # uv sync
just dev            # runbolt --dev
just dev-all        # API server and background worker together
just test           # pytest on SQLite
just test-postgres  # pytest against PostgreSQL
just check          # everything CI runs: lint, format, types, tests, Rust
just rust-dev       # rebuild the extension (debug) after editing Rust
just doctor         # readiness report
just audit          # dependency and security scanners
```

Tests that exercise the native engine use real commits
(`@pytest.mark.django_db(transaction=True)`), because the engine reads on its own
connections.

Useful management commands:

```bash
uv run manage.py generate_resource app_label.ModelName   # typed CRUD API from a model
uv run manage.py generate_rust_models [--check]          # typed Rust structs
uv run manage.py async_migrate --list | --run NAME | --enqueue NAME | --all
uv run manage.py lightning_doctor [--strict] [--json]
uv run manage.py seed_db --users 1000
```

Guidance for AI coding agents working in this repository is in
[AGENTS.md](AGENTS.md) and `.agents/skills/`.

## Deployment

The server is always `manage.py runbolt`; do not put gunicorn, uvicorn, daphne
or hypercorn in front of the application.

**Docker Compose** (development: `docker compose up --build`; production with
Caddy and automatic TLS):

```bash
SECRET_KEY=... POSTGRES_PASSWORD=... DATABASE_URL=... REDIS_URL=... ALLOWED_HOSTS=api.example.com \
DOMAIN=api.example.com LETSENCRYPT_EMAIL=ops@example.com \
docker compose -f docker-compose.prod.yml up --build -d
```

**Kubernetes.** Set your image in `k8s/components/image/kustomization.yaml`
(the release workflow publishes `ghcr.io/<owner>/<repo>:<version>`), then:

```bash
kubectl apply -k k8s/bootstrap   # first time: namespace, service accounts, config
# create the secret: see k8s/examples/secret.example.yaml
just k8s-migrate                 # schema migrations as a Job, same image, waits
kubectl apply -k k8s             # deployment, worker, service, HPA, PDB, policies
```

The ConfigMap's defaults keep the connection count within PostgreSQL's default
limit at the minimum replica count; read its header before raising replicas.

Pick one way to expose the service: `k8s/httproute.yaml` (Gateway API),
`k8s/ingress.yaml` (any Ingress controller, with cert-manager), or
`k8s/caddy-ingress.yaml` (standalone Caddy). Liveness uses `/health/live`,
readiness `/health/ready`.

**Fly.io.** `fly secrets set SECRET_KEY=... DATABASE_URL=... REDIS_URL=...`, then
`fly deploy`. Migrations run as the release command.

## Limitations

- On macOS, SQLite with more than one server process does not work: forked
  workers crash inside Apple's system SQLite. Use one process locally (the
  default with `--dev`) or PostgreSQL. Linux is unaffected.
- The native engine supports PostgreSQL and SQLite. Other backends work through
  the ORM fallback.
- Views served through `mount_django` run at Django's normal speed; the gain
  comes from porting endpoints.
- There is no prebuilt package: projects carry the `django_lightning` source and
  compile the Rust engine when they install, which needs a Rust toolchain (or use
  `--no-rust`).

## License

MIT. See [LICENSE](LICENSE).

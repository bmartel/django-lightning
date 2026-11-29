# AGENTS.md

Guidance for AI coding agents (and new contributors) working in this repository.
The code is the source of truth; when this file and the code disagree, fix this
file.

## What this repository is

- `django_lightning/`: a reusable Django app. It contains the Rust-native query
  engine bridge (`native.py`, `collections.py`), typed settings (`env.py`,
  `conf.py`), health checks, async data migrations, caching, query-plan
  assertions, worker helpers, the developer MCP server, and management commands.
  `admin_ui/` is Lightning Admin: a JSON adapter over the stock `ModelAdmin`
  views (`api.py`, `schema.py`, `site.py`) and the single-page interface in
  `static/lightning_admin/` (plain ES modules written with the vendored Alacris
  builds; no bundler).
  It must stay free of anything specific to the starter project: no imports from
  `app` or `config`.
- `app/`, `config/`, `manage.py`: the starter project that uses it (users,
  tenants, API keys, routes, schemas, tasks).
- `rust_core/`: Cargo workspace built by maturin into `django_lightning._native`.
  Crates: `rust_core_pyo3` (PyO3 bindings only), `db_engine` (query engine),
  `core_utils` (example domain crate), `app_models` (generated typed structs).
- `cli/`: the `create-django-bolt` binary (`new` scaffolds a project, `adopt` adds
  `django_lightning` to an existing one). `tests/`: package tests
  with the `tests/sampleapp` test app. `benchmarks/`: the benchmark harness.
- Stack: Python 3.12+, Django 6, django-bolt 0.13, msgspec, PyO3 0.30, sqlx 0.9.

## Rules that must not be broken

1. **Server.** The only application server is `manage.py runbolt`. Never add or
   suggest uvicorn, gunicorn, daphne or hypercorn.
2. **Tooling.** Use `uv` for every Python operation (`uv sync`, `uv add`,
   `uv run ...`). Do not call `pip` directly. Use `just` recipes where one exists.
3. **Async handlers.** Write `async def` handlers and use the async ORM
   (`afirst`, `acreate`, `acount`, `aexists`, `aupdate`, `adelete`,
   `async for`). Never call blocking ORM, network or hashing code on the event
   loop; move unavoidable sync work to a thread (`asyncio.to_thread`,
   `sync_to_async`). Multi-statement writes go in a sync function wrapped in
   `transaction.atomic()` and called through `sync_to_async`.
4. **Authorization is explicit and defaults to closed.** Every route that returns
   or changes data declares who may call it (`guards=[...]`, or a dependency from
   `app/auth.py` / `app/guards/`). Scope every queryset to the caller. Never
   expose a model list endpoint to all authenticated users without row scoping.
   `register_native_collection` is staff-only unless you pass `guards`.
5. **No secrets or credentials in output.** Do not select or return columns such
   as password or key hashes. List response fields explicitly (`.values(...)`,
   `fields=[...]`).
6. **Settings.** New configuration is a typed field on `EnvSettings`
   (`app/config.py`), read in `config/settings.py`. Do not call
   `os.environ.get()` in application code. Never weaken the production checks in
   `django_lightning/env.py`.
7. **SQL.** User input reaches SQL only as bound parameters. Do not build SQL
   with string formatting. The native engine only receives SQL compiled from a
   queryset.
8. **Developer tooling stays local.** The MCP server and API docs are debug-only.
   Do not add switches that expose them in production.
9. **Tests accompany behaviour changes.** Run `just check` before finishing.
   Tests that hit the API or the native engine use
   `@pytest.mark.django_db(transaction=True)`.
10. **No placeholder domain code.** The starter contains working building blocks
    only (auth, tenancy, health, jobs). Do not add demo entities.

## Lightning Admin rules

- The API never implements admin behaviour itself. An endpoint calls the stock
  `ModelAdmin` or `AdminSite` view and describes its result; permissions,
  validation and saving stay in Django. Do not add an endpoint that reads or
  writes a model directly. The one read of its own is charts and counts
  (`admin_ui/charts.py`): they aggregate the `ModelAdmin`'s own queryset (the
  changelist's, filters included) after checking its view permission, and every
  query is bounded.
- Counts and chart results go through `admin_ui/caching.py`: entries are scoped
  to the user and cleared by `caching.invalidate()`, which every endpoint that
  changes data must call. Durations live in the `AdminSettings` record (edited
  in the admin), not in Django settings.
- Charts are drawn only through `app/chart.js` (`<la-chart-card>`), which fixes
  the palette order, mark sizes and the table view. Do not call ECharts from a
  view.
- Send a value as `{"html": ...}` only when Django marked it safe (`SafeData`).
  Everything else is a plain string and is rendered as text.
- No inline `<script>` or `<style>`, no `style=""` attributes, no third-party
  origins: the pages must work under `default-src 'self'`.
- Files under `static/lightning_admin/vendor/` are generated by
  `just vendor-admin-ui`. Do not edit them.
- Visuals follow Material Design 3. A page fills the content pane with
  `paneHead(...)`, a `.la-pane-body` and, for actions, a docked `.la-pane-foot`;
  nothing floats over content. `admin.css` uses theme tokens (`--ui-*`) and the
  4dp grid only: no literal colours, no new radii or shadows. Reach for an
  `@alacris/ui` component before writing markup.
- Browser code imports Alacris only through `app/lib.js`, so the page has one
  reactive graph. A new field type needs both halves: `schema.field` and
  `app/fields.js`.
- Full reference: `docs/ADMIN.md`.

## Query performance rules

- Prevent N+1 queries: `select_related` for forward relations,
  `prefetch_related`/`Prefetch` for reverse and many-to-many, or select related
  columns directly with `.values("relation__field")`.
- Fetch only the columns you return (`.values`, `.only`, `.defer`).
- Every column used in `filter`, `order_by` or a join needs an index. In tests,
  `await assert_scalable_query(queryset)` (`django_lightning.profiling`) fails on
  table scans and unindexed sorts even when the test table is tiny.
- Page with keysets (`pk__gt=last_seen`), not `OFFSET`. Use
  `django_lightning.pagination.akeyset_chunker` to walk large tables.
- Bound every list: slice querysets, clamp `limit` parameters.
- For read endpoints prefer `native_json_response(queryset)`; it falls back to
  the ORM on its own when something is unsupported.
- Behind PgBouncer in transaction mode set `DB_USE_PGBOUNCER=1`.

## Native engine facts to rely on

- `native_json_response`, `native_object_response`, `fetch_json`,
  `fetch_json_sync` accept any model or `.values()` queryset. `values_list` and
  `prefetch_related` are rejected with `TypeError`.
- Output is equivalent to serializing the ORM result with msgspec. The parity
  suite is `tests/test_native_engine.py`; extend it when adding a column type.
- Native reads use separate connections and see committed data only.
- Unsupported shapes fall back to the ORM (`NativeResult.native` tells which path
  ran). Do not add code that assumes the extension is present; check
  `is_native_available()` only for diagnostics.
- Rust changes: keep PyO3 code in `rust_core_pyo3` and logic in domain crates;
  release the GIL with `py.detach(...)` around blocking or CPU-bound work;
  `cargo fmt`, `cargo clippy -- -D warnings` and `cargo test` must pass
  (`just rust-lint`, `just rust-test`). `unsafe` is forbidden in the domain crates.

## Layout conventions

- Routes: `app/routes/<area>.py` exposing `register_<area>_routes(api)`, mounted
  in `app/api.py`. Schemas: `app/schemas/<area>.py` (`msgspec.Struct`; use
  `django_bolt.serializers.Serializer` when custom validators are needed, and
  `Annotated[..., msgspec.Meta(...)]` for length and pattern limits).
- New Django apps work as usual (`uv run manage.py startapp <name>`, add to
  `INSTALLED_APPS`). Async data migrations go in `<app>/async_migrations/`.
- `uv run manage.py generate_resource app_label.ModelName` generates schemas,
  CRUD routes and tests for an existing model.
- After changing models: `uv run manage.py makemigrations`, and
  `uv run manage.py generate_rust_models` (CI runs it with `--check`).

## Commands

```bash
just install          # uv sync (builds the Rust extension)
just dev              # uv run manage.py runbolt --dev
just dev-all          # API server + SAQ worker
just test             # uv run pytest -q   (SQLite)
just test-postgres    # same suite against PostgreSQL
just lint             # uv run ruff check .
just format           # uv run ruff format .
just check-types      # uv run mypy app config django_lightning
just rust-dev         # rebuild the extension after Rust edits (debug build)
just rust-test        # cargo test --manifest-path rust_core/Cargo.toml
just rust-lint        # cargo fmt --check + clippy -D warnings
just check            # all of the above, as CI runs them
just vendor-admin-ui  # refresh the vendored Alacris builds of Lightning Admin
just doctor           # uv run manage.py lightning_doctor
just audit            # dependency and security scanners
```

First-time setup: `cp .env.example .env && uv sync && uv run manage.py migrate`.

## Skills

Task-specific guidance lives in `.agents/skills/<name>/SKILL.md`. Read the
relevant one before working in that area:

| Skill | Use it for |
| :-- | :-- |
| `django-bolt-core` | `BoltAPI`, routing, parameters, responses |
| `django-bolt-schemas-serializers` | `msgspec.Struct`, `Serializer`, validation |
| `django-bolt-auth-security` | Tokens, API keys, guards, rate limiting, headers |
| `django-bolt-async-orm-db` | Async ORM, query rules, pooling, native reads |
| `django-bolt-rust-interop` | The Rust workspace, PyO3, the native engine |
| `django-bolt-async-migrations` | Two-phase background data migrations |
| `django-bolt-background-workers` | SAQ jobs, cron, worker settings |
| `django-bolt-realtime-mcp` | SSE, WebSockets, the developer MCP server |
| `django-bolt-testing-observability` | Test client, fixtures, logging, latency budget |
| `django-bolt-migration` | Moving an existing Django/DRF/FastAPI app over |
| `django-bolt-docker` | Dockerfile and Compose |
| `django-bolt-kubernetes` | Manifests under `k8s/` |
| `django-bolt-fly-io` | `fly.toml` and Fly deployment |
| `agentic-task-orchestration` | Worktrees, CI monitoring, pull requests |

The existing-project adoption guide is `docs/MIGRATING.md`.

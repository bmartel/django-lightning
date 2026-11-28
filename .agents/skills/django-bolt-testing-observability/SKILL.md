---
name: django-bolt-testing-observability
description: Testing django-bolt handlers with TestClient, AsyncTestClient, WebSocketTestClient, pytest-django transactional fixtures, query scalability assertions, LatencyBudgetMiddleware, OpenAPI Scalar docs, and structured logging.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: testing
  tags: [django-bolt, testing, pytest, testclient, openapi, scalar, logging]
---

# Django-Bolt Testing & Observability

## Test Environment & Fixtures

`pyproject.toml` configures pytest with `DJANGO_SETTINGS_MODULE = "config.test_settings"` and `asyncio_mode = "auto"`. `config/test_settings.py` enables `DEBUG=1`, generates a throwaway `SECRET_KEY`, uses `MD5PasswordHasher` for fast test user creation, adds `tests.sampleapp`, and switches SQLite to a file-backed database (`.test-db.sqlite3`) because the native Rust engine opens its own connections and cannot see SQLite in-memory databases.

### Transaction Isolation & Native Pool Teardown

`TestClient` runs handlers on framework threads and `django_lightning.native` runs queries on its own pooled connections. Both only observe **committed** database writes:

- Always mark database-backed API or native tests with `@pytest.mark.django_db(transaction=True)` or use `transactional_db` (as in `app/tests/conftest.py`). Plain `@pytest.mark.django_db` wraps the test in an uncommitted transaction, causing missing rows, SQLite `database table is locked` errors, and `BoltTestClientWarning`.
- Import `django_db_setup` in the root `conftest.py` so native connection pools are closed before `pytest-django` drops the test database:

```python
# conftest.py
from django_lightning.testing import django_db_setup  # noqa: F401
```

### Testing HTTP & WebSocket Handlers

```python
import pytest
from django_bolt.testing import AsyncTestClient, TestClient, WebSocketTestClient

from app.api import api
from app.models import User


@pytest.mark.django_db(transaction=True)
def test_auth_register_and_login(client, make_user, auth_headers):
    user = make_user("alex")
    resp = client.get("/api/auth/me", headers=auth_headers(user))
    assert resp.status_code == 200
    assert resp.json()["username"] == "alex"


@pytest.mark.django_db(transaction=True)
async def test_async_client():
    await User.objects.acreate(username="async_user", email="async@example.com")
    async with AsyncTestClient(api) as async_client:
        resp = await async_client.get("/health/live")
        assert resp.status_code == 200
```

For WebSocket handlers:

```python
from django_bolt import BoltAPI
from django_bolt.testing import WebSocketTestClient
from django_bolt.websocket import WebSocket

ws_api = BoltAPI()


@ws_api.websocket("/ws/echo")
async def echo(websocket: WebSocket):
    await websocket.accept()
    async for msg in websocket.iter_text():
        await websocket.send_text(msg)


async def test_websocket():
    async with WebSocketTestClient(ws_api, "/ws/echo") as ws:
        await ws.send_text("ping")
        assert await ws.receive_text() == "ping"
```

## Middleware, Latency Budget & OpenAPI

`django_lightning.middleware.LatencyBudgetMiddleware` sets `X-Request-ID`, `X-Response-Time-Ms`, and `X-Latency-Budget-Passed`, records per-process statistics in `LATENCY_TRACKER`, and logs a warning when elapsed time exceeds `LIGHTNING["LATENCY_BUDGET_MS"]` (default `100.0` ms). Passing `strict_mode=True` raises `LatencyBudgetExceededError` on budget overrun.

`LatencyBudgetMiddleware` is Python middleware (excluding `/docs*`, `/openapi.json`, `/mcp*` by default). In `app/api.py`, `TimingMiddleware`, `LoggingMiddleware`, `validate_response`, and Scalar OpenAPI docs (`/docs`) are gated by `settings.DEBUG`:

```python
from django.conf import settings
from django_bolt import (
    BoltAPI,
    LoggingMiddleware,
    OpenAPIConfig,
    ScalarRenderPlugin,
    TimingMiddleware,
)

from django_lightning.middleware import LatencyBudgetMiddleware

DEBUG = settings.DEBUG

api = BoltAPI(
    validate_response=DEBUG,
    enable_logging=DEBUG,
    middleware=[
        LatencyBudgetMiddleware,
        *([TimingMiddleware, LoggingMiddleware] if DEBUG else []),
    ],
    openapi_config=OpenAPIConfig(
        title="Django Lightning API",
        version="1.0.0",
        path="/docs",
        render_plugins=[ScalarRenderPlugin()],
        enabled=DEBUG,
    ),
)
```

### Verifying Latency Headers

```python
from django_bolt.testing import TestClient

from app.api import api


def test_health_live_latency_headers():
    client = TestClient(api)
    response = client.get("/health/live")
    assert response.status_code == 200
    assert "X-Request-ID" in response.headers
    assert "X-Response-Time-Ms" in response.headers
    assert response.headers.get("X-Latency-Budget-Passed") in ("true", "false")
```

## Query Scalability Assertions (`django_lightning.profiling`)

`assert_scalable_query` runs `EXPLAIN (FORMAT JSON)` with `SET LOCAL enable_seqscan = OFF` inside a rolled-back transaction on PostgreSQL (or `EXPLAIN QUERY PLAN` on SQLite) so missing indexes fail tests even on small datasets:

```python
import pytest

from app.models import User
from django_lightning.profiling import UnscalableQueryError, assert_scalable_query


@pytest.mark.django_db(transaction=True)
async def test_user_pk_query_is_scalable():
    queryset = User.objects.filter(id=1).order_by("id")
    report = await assert_scalable_query(queryset)
    assert report.is_scalable is True
```

## Structured Logging, Diagnostics & Benchmarks

- **Structured JSON Logs (`django_lightning.logging.JsonFormatter`)**: Set `LOG_FORMAT=json` and `LOG_LEVEL=INFO` (or `DEBUG` to log SQL statements from `django.db.backends`).
- **Project Diagnostics**: Run `uv run manage.py lightning_doctor` (`--strict` / `--json`) and `uv run manage.py check --deploy --fail-level WARNING`.
- **Benchmarks**: Measure throughput and latency percentiles against DRF and async ORM baselines with `uv sync --group bench && uv run python benchmarks/run.py` (or `./scripts/bench.sh` against a running server).

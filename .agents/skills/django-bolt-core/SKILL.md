---
name: django-bolt-core
description: Core BoltAPI setup, route registration, HTTP methods, typed parameter extraction (Query, Path, Header, Cookie, Form, File, Body, Depends), responses, headers/cookies, sub-app mounting, and lifespan hooks.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: web-framework
  tags: [django, django-bolt, boltapi, routing, parameters, responses]
---

# Django-Bolt Core Routing & Parameter Extraction

## Core Rules

- **Sole Server Engine**: Serve the project with `uv run manage.py runbolt --dev` locally and `uv run manage.py runbolt --host 0.0.0.0 --port 8000 --processes N` in production (or `python manage.py runbolt ...` in container images without `uv`). Never use `uvicorn`, `gunicorn`, `daphne`, or `hypercorn`.
- **Async First**: Declare route handlers as `async def` and use Django's async ORM methods (`afirst`, `acreate`, `aupdate`, `adelete`, `acount`, `aexists`, `async for`).
- **Explicit Parameter Annotations**: Annotate parameters with `Query`, `Path`, `Header`, `Cookie`, `Form`, `File`, `Body`, or `Depends` from `django_bolt.param_functions` (or `Depends` from `django_bolt`).
- **Response Validation**: Set `response_model` on route decorators to validate and document output schemas with `msgspec.Struct` or `django_bolt.serializers.Serializer`. In `app/api.py`, `validate_response` is enabled when `settings.DEBUG` is true and disabled in production to avoid per-response validation overhead.
- **Query Discipline**: Prevent N+1 queries with `select_related`/`prefetch_related` and avoid overfetching columns with `.only()`, `.defer()`, or `.values()`.

## `BoltAPI` Constructor & Starter Setup

In the starter project (`app/api.py`), `BoltAPI` enables debug diagnostics (`validate_response`, `TimingMiddleware`, `LoggingMiddleware`, and Scalar OpenAPI docs at `/docs`) only when `settings.DEBUG` is true, while keeping `LatencyBudgetMiddleware` active:

```python
from contextlib import asynccontextmanager

from django.conf import settings
from django_bolt import (
    BoltAPI,
    CompressionConfig,
    LoggingMiddleware,
    OpenAPIConfig,
    ScalarRenderPlugin,
    TimingMiddleware,
)

import django_lightning
from django_lightning.health import register_health_routes
from django_lightning.middleware import LatencyBudgetMiddleware


@asynccontextmanager
async def lifespan(app: BoltAPI):
    # Startup work (open clients, warm caches)
    yield
    # Shutdown work (close clients)


DEBUG = settings.DEBUG

api = BoltAPI(
    prefix="",
    trailing_slash="strip",  # "strip", "append", or "keep"
    validate_response=DEBUG,
    compression=CompressionConfig(),
    enable_logging=DEBUG,
    middleware=[
        LatencyBudgetMiddleware,
        *([TimingMiddleware, LoggingMiddleware] if DEBUG else []),
    ],
    openapi_config=OpenAPIConfig(
        title="Django Lightning API",
        version=django_lightning.__version__,
        path="/docs",
        render_plugins=[ScalarRenderPlugin()],
        enabled=DEBUG,
    ),
    lifespan=lifespan,
)

register_health_routes(api)
```

`BoltAPI` exposes `lifespan=` (an async context manager factory receiving the `BoltAPI` instance) rather than `@api.on_event(...)` decorators.

## Route Handlers & Parameter Extraction

```python
from typing import Annotated

import msgspec
from django_bolt import BoltAPI, Depends, FileSize, Request, UploadFile
from django_bolt.param_functions import Body, Cookie, File, Form, Header, Path, Query

api = BoltAPI()


class ItemIn(msgspec.Struct):
    name: str


@api.get("/search")
async def search(
    q: Annotated[str, Query(min_length=1, max_length=100)],
    page: Annotated[int, Query(ge=1)] = 1,
    limit: Annotated[int, Query(ge=1, le=100)] = 20,
):
    return {"query": q, "page": page, "limit": limit}


@api.get("/users/{user_id}")
async def get_user(user_id: Annotated[int, Path(ge=1)]):
    return {"user_id": user_id}


@api.post("/items")
async def create_item(payload: Annotated[ItemIn, Body()]):
    return {"name": payload.name}


@api.get("/client-info")
async def client_info(
    x_api_key: Annotated[str, Header(alias="X-Api-Key")],
    session_id: Annotated[str | None, Cookie()] = None,
):
    return {"key": x_api_key, "session": session_id}


@api.post("/upload")
async def upload_file(
    title: Annotated[str, Form()],
    file: Annotated[
        UploadFile,
        File(max_size=FileSize.MB_30, allowed_types=["image/*", "application/pdf"]),
    ],
):
    content = await file.read()
    return {"filename": file.filename, "size": len(content)}


async def request_id_dep(request: Request) -> str:
    return request.headers.get("x-request-id", "")


@api.get("/trace")
async def trace(request_id: str = Depends(request_id_dep)):
    return {"request_id": request_id}
```

## Response Types

```python
from django_bolt import BoltAPI, JSON, Response, StreamingResponse
from django_bolt.responses import FileResponse, HTML, PlainText, Redirect

api = BoltAPI()


@api.get("/data")
async def get_data():
    return {"status": "ok"}


@api.post("/session")
async def create_session():
    return Response({"token": "example"}, status_code=201).set_cookie(
        "session_id", "example", httponly=True, secure=True, samesite="Lax"
    )


@api.get("/old-url")
async def old_url():
    return Redirect("/new-url", status_code=301)


@api.get("/text")
async def text_view():
    return PlainText("ok")
```

Note on `FileResponse`: `settings.BOLT_ALLOWED_FILE_PATHS` restricts which directories `FileResponse` may serve from when configured.

Note on `Response(raw_bytes)`: passing `bytes` (e.g. from `django_lightning.native.raw_json_response`) sends the pre-encoded JSON buffer directly without re-serialization.

## Route Composition & Mounting

- **Route registration functions** (project convention in `app/routes/`): define `register_<domain>_routes(api: BoltAPI)` in `<app>/routes/<domain>.py` and call it from `app/api.py`.
- **`Router`**: group routes on a `Router(prefix=...)` and attach with `api.include_router(router, prefix=...)`.
- **Sub-applications**: attach an independent `BoltAPI` (with its own middleware/config) via `api.mount("/v2", sub_api)`.
- **Django ASGI mount**: serve existing Django URLs, DRF views, or Django admin under the same `runbolt` server with `api.mount_django("/")` (or `api.mount_django("/admin", clear_root_path=True)` when Django's `urlpatterns` already include `/admin/`).

## Relevant Settings (`BOLT_*`)

- `BOLT_AUTHENTICATION_CLASSES`: default authentication backends for routes that do not pass `auth=`.
- `BOLT_DEFAULT_PERMISSION_CLASSES`: default guards when no `guards=` are passed (defaults to `[AllowAny()]`).
- `BOLT_TRUSTED_PROXIES`: list of proxy IPs or CIDR ranges whose `X-Forwarded-For` header is trusted for `@rate_limit`.
- `BOLT_MAX_UPLOAD_SIZE`: default upload size limit in bytes (set to `10 * 1024 * 1024` in `config/settings.py`).
- `BOLT_ALLOWED_FILE_PATHS`: allowlist of directories for `FileResponse`.
- `BOLT_API`: optional explicit list of `"module:varname"` API entrypoints if not using autodiscovery.

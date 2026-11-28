---
name: django-bolt-realtime-mcp
description: Realtime streaming endpoints (SSE, EventSourceResponse, StreamingResponse), WebSockets, and Model Context Protocol (bolt-mcp and django_lightning.mcp) integration.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: realtime
  tags: [django-bolt, websocket, sse, streaming, mcp, model-context-protocol, bolt-mcp]
---

# Django-Bolt Realtime & MCP Integration

## Server-Sent Events (SSE) & Streaming Responses

`StreamingResponse` supports async generators with `text/event-stream` or `text/plain`. Set `Cache-Control: no-cache` and `X-Accel-Buffering: no` so reverse proxies do not buffer chunks (see `app/routes/realtime.py`):

```python
import asyncio
import json
import time

from django_bolt import BoltAPI, EventSourceResponse, ServerSentEvent, StreamingResponse

api = BoltAPI()


@api.get("/api/events/sse")
async def sse_events():
    async def event_generator():
        for tick in range(1, 11):
            await asyncio.sleep(1)
            data = json.dumps({"event_id": tick, "timestamp": time.time()})
            yield f"id: {tick}\ndata: {data}\n\n"

    return StreamingResponse(
        event_generator(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@api.get("/api/events/auto", response_class=EventSourceResponse)
async def sse_auto():
    for tick in range(1, 5):
        await asyncio.sleep(0.5)
        yield ServerSentEvent(data={"tick": tick}, event="update", id=str(tick))
```

Note: keep demo streams bounded, and add authentication/rate limits and periodic keep-alives on long-lived production streams.

## WebSockets

Register WebSocket handlers with `@api.websocket(...)` and `django_bolt.websocket.WebSocket`:

```python
from django_bolt import BoltAPI
from django_bolt.websocket import WebSocket

api = BoltAPI()


@api.websocket("/ws/echo")
async def websocket_echo(websocket: WebSocket):
    await websocket.accept()
    async for message in websocket.iter_text():
        await websocket.send_text(f"Echo: {message}")
```

WebSocket routes can also take `auth=[...]`, `guards=[...]`, and path parameters (`/ws/{room_id}`), and can be tested in memory with `django_bolt.testing.WebSocketTestClient`.

## Custom MCP Servers (`bolt-mcp`)

`bolt-mcp` mounts a Streamable HTTP MCP endpoint at `/mcp` via `api.mount_mcp(mcp)`:

```python
from bolt_mcp import MCP
from django_bolt import BoltAPI

from app.models import User

api = BoltAPI()
mcp = MCP("my-mcp-server", "1.0.0")


@mcp.tool(name="count_active_users", description="Count active users via Django async ORM")
async def count_active_users() -> dict[str, int]:
    return {"count": await User.objects.filter(is_active=True).acount()}


@mcp.resource("config://app", mime_type="application/json")
async def app_config() -> str:
    return '{"service": "django-lightning"}'


@mcp.prompt
async def summarize(topic: str) -> str:
    return f"Write a concise summary about: {topic}"


api.mount_mcp(mcp)
```

## Built-in Developer MCP Server (`django_lightning.mcp`)

The starter project mounts the built-in developer MCP server in `app/api.py`:

```python
from app.tasks import MCP_ENQUEUEABLE_JOBS, queue
from django_lightning.mcp import setup_mcp_server

setup_mcp_server(api, queue=queue, enqueueable_jobs=MCP_ENQUEUEABLE_JOBS)
```

Registered tools in `django_lightning/mcp.py`:
- `count_users`: counts rows on `get_user_model()`.
- `inspect_db_schema`: lists non-framework models, columns, indexes, and constraints.
- `run_query_explain`: validates a single read-only SQL statement (`validate_read_only_sql`) and runs `EXPLAIN` inside a rolled-back transaction without executing the query.
- `get_async_migration_status`: lists `django_lightning.models.AsyncMigration` rows and progress.
- `enqueue_job`: registered only when `queue` is supplied and `enqueueable_jobs` is non-empty; rejects any job name not in `enqueueable_jobs`.
- `get_latency_metrics`: returns in-process stats from `LATENCY_TRACKER.get_stats()`.
- `get_native_engine_status`: returns native extension availability, version, and `pool_stats()`.

### Security Guards on `/mcp`

1. **Debug-Only Guard**: `setup_mcp_server` checks `settings.DEBUG and settings.ENABLE_MCP_SERVER`. `EnvSettings.load_from_env` forces `ENABLE_MCP_SERVER = False` whenever `DEBUG` is off, and `manage.py check --deploy` fails with `django_lightning.E003` if `ENABLE_MCP_SERVER` is enabled.
2. **Loopback Restriction**: `setup_mcp_server` passes `allowed_hosts` and `allowed_origins` limited to `localhost`, `127.0.0.1`, and `[::1]` to `api.mount_mcp(...)` to block DNS rebinding and cross-origin browser requests (`403`).
3. **Read-Only EXPLAIN & Job Allowlist**: `run_query_explain` rejects multiple statements (`;`) and write/DDL/session keywords (`UnsafeSQLError`), and `enqueue_job` only enqueues explicitly allow-listed function names.

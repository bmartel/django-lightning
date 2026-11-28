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
from app.routes.auth import register_auth_routes
from app.routes.native import register_native_routes
from app.routes.realtime import register_realtime_routes
from app.routes.tenants import register_tenant_routes
from app.tasks import MCP_ENQUEUEABLE_JOBS, queue
from django_lightning.health import register_health_routes
from django_lightning.mcp import setup_mcp_server
from django_lightning.middleware import LatencyBudgetMiddleware

DEBUG = settings.DEBUG

# Response validation, verbose timing/logging middleware and the interactive API
# docs are development diagnostics: they add per-request cost or expose the API
# surface, so they are only enabled in DEBUG.
api = BoltAPI(
    prefix="",
    trailing_slash="strip",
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
        description="High-performance Django API built on django-bolt and django-lightning.",
        path="/docs",
        render_plugins=[ScalarRenderPlugin()],
        enabled=DEBUG,
    ),
)

register_health_routes(api)
register_auth_routes(api)
register_tenant_routes(api)
register_realtime_routes(api)
register_native_routes(api)

# Developer MCP server at /mcp. A no-op unless DEBUG and ENABLE_MCP_SERVER are on.
setup_mcp_server(api, queue=queue, enqueueable_jobs=MCP_ENQUEUEABLE_JOBS)

"""Request latency budget tracking for django-bolt APIs."""

from __future__ import annotations

import itertools
import logging
import os
import re
import time
from collections import deque
from typing import Any

from django_bolt import BaseMiddleware, Request, Response

from django_lightning.conf import get_setting

logger = logging.getLogger("django_lightning.middleware")

# Process-unique request IDs: a random per-process prefix plus a counter. Far
# cheaper than uuid4() per request while staying unique across processes.
_TRACE_PREFIX = os.urandom(8).hex()
_TRACE_COUNTER = itertools.count(1)

# A client-supplied X-Request-ID is echoed into response headers and logs, so it
# is only accepted when it is short and made of harmless characters.
_SAFE_REQUEST_ID = re.compile(r"[A-Za-z0-9._:\-]{1,128}")


def _next_trace_id() -> str:
    return f"{_TRACE_PREFIX}{next(_TRACE_COUNTER):08x}"


def _request_id(request: Request) -> str:
    supplied = request.headers.get("x-request-id")
    if supplied and _SAFE_REQUEST_ID.fullmatch(supplied):
        return supplied
    return _next_trace_id()


class LatencyBudgetExceededError(RuntimeError):
    """Raised in strict mode when a request exceeds the latency budget."""


class LatencyMetricsTracker:
    """In-process latency counters for the current server process.

    These are diagnostics for development and the MCP tooling. Each server process
    keeps its own counters; use a metrics backend for fleet-wide numbers.
    """

    def __init__(self) -> None:
        self.reset()

    def reset(self) -> None:
        self.total_requests = 0
        self.budget_passed = 0
        self.budget_exceeded = 0
        self.total_latency_ms = 0.0
        self.max_latency_ms = 0.0
        self.min_latency_ms = float("inf")
        # Bounded ring buffer: O(1) append and eviction.
        self.recent_latencies: deque[dict[str, Any]] = deque(maxlen=100)

    def record(self, method: str, path: str, elapsed_ms: float, passed: bool) -> None:
        self.total_requests += 1
        self.total_latency_ms += elapsed_ms
        self.max_latency_ms = max(self.max_latency_ms, elapsed_ms)
        self.min_latency_ms = min(self.min_latency_ms, elapsed_ms)
        if passed:
            self.budget_passed += 1
        else:
            self.budget_exceeded += 1
        self.recent_latencies.append(
            {
                "method": method,
                "path": path,
                "latency_ms": round(elapsed_ms, 2),
                "passed": passed,
                "timestamp": time.time(),
            }
        )

    def get_stats(self) -> dict[str, Any]:
        total = self.total_requests
        return {
            "total_requests": total,
            "budget_passed": self.budget_passed,
            "budget_exceeded": self.budget_exceeded,
            "avg_latency_ms": round(self.total_latency_ms / total, 2) if total else 0.0,
            "max_latency_ms": round(self.max_latency_ms, 2),
            "min_latency_ms": round(self.min_latency_ms, 2) if total else 0.0,
            "compliance_rate_pct": round(self.budget_passed / total * 100, 1) if total else 100.0,
            "recent_requests": list(self.recent_latencies)[-10:],
        }


LATENCY_TRACKER = LatencyMetricsTracker()


class LatencyBudgetMiddleware(BaseMiddleware):
    """Measure each request against a latency budget.

    Adds ``X-Request-ID``, ``X-Response-Time-Ms`` and ``X-Latency-Budget-Passed``
    response headers, records the timing in :data:`LATENCY_TRACKER`, and logs a
    warning when the budget (``LIGHTNING["LATENCY_BUDGET_MS"]``, default 100 ms) is
    exceeded.

    This is Python middleware and therefore runs on every request it covers. It
    costs a few microseconds; leave it out of the middleware list on endpoints
    where even that matters and measure at the proxy instead.
    """

    # Long-lived or tooling endpoints are not meaningful against a request budget.
    exclude_paths: list[str] = ["/docs*", "/openapi.json", "/mcp*"]

    def __init__(
        self,
        get_response,
        max_latency_ms: float | None = None,
        strict_mode: bool = False,
    ) -> None:
        super().__init__(get_response)
        self.max_latency_ms = float(
            get_setting("LATENCY_BUDGET_MS") if max_latency_ms is None else max_latency_ms
        )
        self.strict_mode = strict_mode

    async def process_request(self, request: Request) -> Response:
        start = time.perf_counter()
        trace_id = _request_id(request)

        response = await self.get_response(request)

        elapsed_ms = (time.perf_counter() - start) * 1000.0
        passed = elapsed_ms <= self.max_latency_ms

        response.headers["X-Request-ID"] = trace_id
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"
        response.headers["X-Latency-Budget-Passed"] = "true" if passed else "false"

        LATENCY_TRACKER.record(request.method, request.path, elapsed_ms, passed)

        if not passed:
            logger.warning(
                "Latency budget exceeded (%.0f ms): %s %s took %.2f ms [request_id=%s]",
                self.max_latency_ms,
                request.method,
                request.path,
                elapsed_ms,
                trace_id,
            )
            if self.strict_mode:
                raise LatencyBudgetExceededError(
                    f"{request.method} {request.path} took {elapsed_ms:.2f} ms "
                    f"(budget {self.max_latency_ms:.0f} ms)"
                )

        return response

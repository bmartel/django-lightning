"""Unit tests for query scalability profiler and latency budget middleware."""

import pytest
from django_bolt.testing import TestClient

from app.models import User
from django_lightning.profiling import (
    QueryScalabilityProfiler,
    UnscalableQueryError,
    assert_scalable_query,
)


@pytest.mark.django_db(transaction=True)
async def test_query_scalability_profiler_indexed_query():
    """Verify that querying by primary key is recognized as a scalable indexed query."""
    user = await User.objects.acreate(username="profiler_user", email="profiler@example.com")

    queryset = User.objects.filter(id=user.id).order_by("id")
    report = await QueryScalabilityProfiler.analyze_queryset(queryset)

    assert report.is_scalable is True
    assert len(report.detected_issues) == 0


@pytest.mark.django_db(transaction=True)
async def test_assert_scalable_query_unindexed_scan():
    """Verify that assert_scalable_query detects unindexed filter conditions."""
    # Searching by unindexed 'bio' column triggers full table scan detection
    queryset = User.objects.filter(bio="unindexed bio query search").order_by()

    with pytest.raises(UnscalableQueryError) as exc_info:
        await assert_scalable_query(queryset)

    assert "Query failed scalability assertion!" in str(exc_info.value)
    assert (
        "Unindexed" in str(exc_info.value)
        or "SCAN TABLE" in str(exc_info.value)
        or "Seq Scan" in str(exc_info.value)
    )


@pytest.mark.django_db(transaction=True)
async def test_assert_scalable_query_allow_seq_scan():
    """Verify allow_seq_scan=True bypasses table scan errors when order_by is cleared."""
    queryset = User.objects.filter(bio="unindexed bio query search").order_by()
    report = await assert_scalable_query(queryset, allow_seq_scan=True)

    assert report.raw_plan is not None


def _latency_client(**middleware_kwargs):
    from django_bolt import BoltAPI

    from django_lightning.middleware import LatencyBudgetMiddleware

    class Configured(LatencyBudgetMiddleware):
        def __init__(self, get_response):
            super().__init__(get_response, **middleware_kwargs)

    api = BoltAPI(middleware=[Configured])

    @api.get("/ping")
    async def ping():
        return {"ok": True}

    return TestClient(api)


def test_latency_budget_middleware_headers():
    from django_lightning.middleware import LATENCY_TRACKER

    LATENCY_TRACKER.reset()
    response = _latency_client().get("/ping")

    assert response.status_code == 200
    assert float(response.headers["X-Response-Time-Ms"]) >= 0
    assert response.headers["X-Latency-Budget-Passed"] == "true"
    assert response.headers["X-Request-ID"]
    stats = LATENCY_TRACKER.get_stats()
    assert stats["total_requests"] == 1
    assert stats["compliance_rate_pct"] == 100.0


def test_latency_budget_violation_is_flagged():
    response = _latency_client(max_latency_ms=0.0).get("/ping")
    assert response.status_code == 200
    assert response.headers["X-Latency-Budget-Passed"] == "false"


@pytest.mark.parametrize(
    ("supplied", "echoed"),
    [
        ("req-123_abc.DEF:456", True),
        ("a" * 128, True),
        ("a" * 129, False),
        ("has space", False),
        ("<script>alert(1)</script>", False),
        ("line\tbreak", False),
        ("", False),
    ],
)
def test_client_request_ids_are_only_echoed_when_safe(supplied, echoed):
    response = _latency_client().get("/ping", headers={"X-Request-ID": supplied})
    returned = response.headers["X-Request-ID"]
    assert (returned == supplied) is echoed
    assert returned.replace("-", "").replace("_", "").replace(".", "").replace(":", "").isalnum()


def test_tracker_statistics_are_bounded():
    from django_lightning.middleware import LatencyMetricsTracker

    tracker = LatencyMetricsTracker()
    assert tracker.get_stats()["min_latency_ms"] == 0.0
    for i in range(250):
        tracker.record("GET", f"/p/{i}", float(i), passed=i < 200)
    stats = tracker.get_stats()
    assert stats["total_requests"] == 250
    assert stats["budget_exceeded"] == 50
    assert stats["max_latency_ms"] == 249.0
    assert stats["min_latency_ms"] == 0.0
    assert len(tracker.recent_latencies) == 100
    assert len(stats["recent_requests"]) == 10

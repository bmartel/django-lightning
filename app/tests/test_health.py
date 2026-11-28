import pytest
from django_bolt import BoltAPI
from django_bolt.testing import TestClient

import django_lightning
from django_lightning import health
from django_lightning.health import register_health_routes
from django_lightning.native import is_native_available


def test_liveness_needs_no_database(client_without_db):
    response = client_without_db.get("/health/live")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "version": django_lightning.__version__}


@pytest.fixture
def client_without_db():
    api = BoltAPI()
    register_health_routes(api)
    return TestClient(api)


@pytest.mark.django_db(transaction=True)
@pytest.mark.parametrize("path", ["/health", "/health/ready"])
def test_readiness_reports_dependencies(client_without_db, path):
    response = client_without_db.get(path)
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["database"] == "connected"
    assert body["cache"] == "connected"
    assert body["version"] == django_lightning.__version__
    assert body["native"] is is_native_available()


@pytest.mark.django_db(transaction=True)
def test_readiness_fails_with_503_when_the_database_is_down(client_without_db, monkeypatch):
    def broken(alias):
        raise ConnectionError("database unavailable")

    monkeypatch.setattr(health, "_ping_database", broken)
    response = client_without_db.get("/health/ready")
    # Orchestrators act on the status code, not the body.
    assert response.status_code == 503
    assert response.json()["status"] == "down"
    assert response.json()["database"] == "disconnected"
    # Liveness is unaffected, so the instance is drained rather than restarted.
    assert client_without_db.get("/health/live").status_code == 200


@pytest.mark.django_db(transaction=True)
def test_cache_outage_degrades_unless_required(monkeypatch):
    async def cache_down():
        return False

    monkeypatch.setattr(health, "_cache_ok", cache_down)

    tolerant = BoltAPI()
    register_health_routes(tolerant, version="9.9.9")
    response = TestClient(tolerant).get("/health")
    assert response.status_code == 200
    assert response.json()["status"] == "degraded"
    assert response.json()["version"] == "9.9.9"

    strict = BoltAPI()
    register_health_routes(strict, cache_required=True)
    assert TestClient(strict).get("/health").status_code == 503

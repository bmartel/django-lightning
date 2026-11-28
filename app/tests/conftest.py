import pytest
from django.contrib.auth import get_user_model
from django_bolt.testing import TestClient

STRONG_PASSWORD = "v3ry-Str0ng-Passphrase!"


@pytest.fixture
def client(transactional_db):
    """API test client.

    Handlers run on their own database connections, so anything they write is
    really committed; ``transactional_db`` flushes the tables after each test.
    """
    from app.api import api

    return TestClient(api)


@pytest.fixture
def make_user(transactional_db):
    def _make(username="alex", *, password=STRONG_PASSWORD, **extra):
        user_model = get_user_model()
        extra.setdefault("email", f"{username}@example.com")
        return user_model.objects.create_user(username=username, password=password, **extra)

    return _make


@pytest.fixture
def auth_headers():
    from app.auth import create_token

    def _headers(user):
        return {"Authorization": f"Bearer {create_token(user)}"}

    return _headers

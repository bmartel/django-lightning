import datetime as dt

import pytest
from asgiref.sync import async_to_sync
from django.contrib.auth.hashers import make_password
from django.utils import timezone

from app.auth import authenticate_api_key, create_api_key, hash_api_key
from app.models import APIKey

pytestmark = pytest.mark.django_db(transaction=True)


def _create_key(user, **kwargs):
    return async_to_sync(create_api_key)(user, **kwargs)


def test_api_key_authenticates_and_is_stored_only_as_a_keyed_hash(client, make_user):
    user = make_user("apikeyuser")
    key, raw = _create_key(user, name="CLI access")

    assert raw.startswith("bolt_")
    assert key.prefix == raw[:12]
    # Neither the raw key nor a reversible form of it is stored.
    assert raw not in key.key_hash
    assert key.key_hash == hash_api_key(raw)
    assert len(key.key_hash) == 64

    response = client.get("/api/auth/me", headers={"X-API-Key": raw})
    assert response.status_code == 200
    assert response.json()["username"] == "apikeyuser"


@pytest.mark.parametrize(
    "bad_key",
    ["invalid_key_123", "bolt_", "bolt_" + "a" * 43, "bolt_" + "x" * 500, "", "Bearer abc"],
)
def test_invalid_api_keys_are_rejected(client, make_user, bad_key):
    _create_key(make_user("apikeyuser"))
    assert client.get("/api/auth/me", headers={"X-API-Key": bad_key}).status_code == 401


def test_revoked_expired_and_orphaned_keys_stop_working(client, make_user):
    user = make_user("apikeyuser")
    key, raw = _create_key(user)
    headers = {"X-API-Key": raw}
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    APIKey.objects.filter(pk=key.pk).update(is_active=False)
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    APIKey.objects.filter(pk=key.pk).update(
        is_active=True, expires_at=timezone.now() - dt.timedelta(seconds=1)
    )
    assert client.get("/api/auth/me", headers=headers).status_code == 401

    APIKey.objects.filter(pk=key.pk).update(expires_at=timezone.now() + dt.timedelta(hours=1))
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    # A key outlives neither its owner's deactivation...
    type(user).objects.filter(pk=user.pk).update(is_active=False)
    assert client.get("/api/auth/me", headers=headers).status_code == 401


def test_authentication_is_a_single_indexed_lookup(make_user, django_assert_max_num_queries):
    _, raw = _create_key(make_user("apikeyuser"))
    with django_assert_max_num_queries(1):
        principal = async_to_sync(authenticate_api_key)(raw)
    assert principal is not None
    assert principal.auth_type == "api_key"


def test_legacy_password_hashed_keys_still_work_and_are_upgraded(client, make_user):
    """Keys issued before the switch to keyed hashes keep working, then migrate."""
    user = make_user("legacyuser")
    raw = "bolt_legacy-key-issued-by-an-older-version-000000"
    legacy = APIKey.objects.create(
        user=user, name="Old key", prefix=raw[:12], key_hash=make_password(raw)
    )

    assert client.get("/api/auth/me", headers={"X-API-Key": raw}).status_code == 200
    legacy.refresh_from_db()
    assert legacy.key_hash == hash_api_key(raw)

    # Still valid after the upgrade, and a wrong key with the same prefix is not.
    assert client.get("/api/auth/me", headers={"X-API-Key": raw}).status_code == 200
    assert client.get("/api/auth/me", headers={"X-API-Key": raw[:-1] + "X"}).status_code == 401

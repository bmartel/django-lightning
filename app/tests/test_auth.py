import time

import jwt
import pytest
from django.conf import settings
from django.contrib.auth import get_user_model

from app.auth import create_refresh_token, create_token
from app.tests.conftest import STRONG_PASSWORD

User = get_user_model()

pytestmark = pytest.mark.django_db(transaction=True)


def _register(client, **overrides):
    payload = {
        "username": "alex",
        "email": "alex@example.com",
        "password": STRONG_PASSWORD,
        **overrides,
    }
    return client.post("/api/auth/register", json=payload)


def _login(client, username="alex", password=STRONG_PASSWORD):
    return client.post("/api/auth/login", json={"username": username, "password": password})


def test_register_login_profile_and_update(client):
    registered = _register(client, bio="Building fast APIs", avatar_url="https://example.com/a.png")
    assert registered.status_code == 201
    body = registered.json()
    assert body["username"] == "alex"
    assert body["bio"] == "Building fast APIs"
    assert "password" not in body

    tokens = _login(client)
    assert tokens.status_code == 200
    token_body = tokens.json()
    assert token_body["token_type"] == "bearer"
    assert token_body["expires_in"] == settings.JWT_ACCESS_TTL_SECONDS
    headers = {"Authorization": f"Bearer {token_body['access_token']}"}

    me = client.get("/api/auth/me", headers=headers)
    assert me.status_code == 200
    assert me.json()["email"] == "alex@example.com"

    patched = client.patch("/api/auth/me", headers=headers, json={"bio": "  Bolt enthusiast  "})
    assert patched.status_code == 200
    assert patched.json()["bio"] == "Bolt enthusiast"
    assert User.objects.get(username="alex").bio == "Bolt enthusiast"


@pytest.mark.parametrize(
    "overrides",
    [
        {"username": "al"},
        {"username": "   "},
        {"username": "has spaces"},
        {"username": "x" * 151},
        {"email": "not-an-email"},
        {"email": "a@b"},
        {"password": "short"},
        {"password": "          "},
        {"password": "password123"},  # common password
        {"password": "12345678901234"},  # entirely numeric
        {"password": "alex@example.com"},  # same as the email address
        {"password": "x" * 129},
        {"bio": "b" * 501},
        {"avatar_url": "ftp://invalid-scheme.example/pic.png"},
        {"avatar_url": "javascript:alert(1)"},
        {"avatar_url": "https://example.com/" + "a" * 200},
    ],
)
def test_registration_rejects_invalid_input(client, overrides):
    response = _register(client, **overrides)
    assert response.status_code in (400, 422), response.text
    assert not User.objects.exists()


def test_registration_rejects_duplicates_and_can_be_disabled(client, settings):
    assert _register(client).status_code == 201
    assert _register(client, email="other@example.com").status_code == 400
    assert _register(client, username="other").status_code == 400

    settings.ALLOW_REGISTRATION = False
    closed = _register(client, username="newcomer", email="new@example.com")
    assert closed.status_code == 403
    assert not User.objects.filter(username="newcomer").exists()


def test_login_failures_are_indistinguishable(client, make_user):
    make_user("alex")
    wrong_password = _login(client, password="wrong-password-123")
    unknown_user = _login(client, username="nobody")
    assert wrong_password.status_code == unknown_user.status_code == 401
    assert wrong_password.json() == unknown_user.json()


def test_deactivated_accounts_cannot_log_in_or_use_existing_tokens(client, make_user, auth_headers):
    user = make_user("alex")
    headers = auth_headers(user)
    refresh = create_refresh_token(user)
    assert client.get("/api/auth/me", headers=headers).status_code == 200

    User.objects.filter(pk=user.pk).update(is_active=False)

    assert _login(client).status_code == 401
    assert client.get("/api/auth/me", headers=headers).status_code == 401
    assert client.post("/api/auth/refresh", json={"refresh_token": refresh}).status_code == 401


def test_refresh_token_flow(client, make_user):
    user = make_user("alex")
    tokens = _login(client).json()

    refreshed = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert refreshed.status_code == 200
    new_access = refreshed.json()["access_token"]
    assert (
        client.get("/api/auth/me", headers={"Authorization": f"Bearer {new_access}"}).status_code
        == 200
    )

    # An access token is not accepted where a refresh token is required...
    assert (
        client.post("/api/auth/refresh", json={"refresh_token": tokens["access_token"]}).status_code
        == 401
    )
    # ...and a refresh token cannot be used to call the API.
    as_access = client.get(
        "/api/auth/me", headers={"Authorization": f"Bearer {tokens['refresh_token']}"}
    )
    assert as_access.status_code == 401

    # Changing the password revokes every refresh token issued before it.
    user.set_password("An0ther-Str0ng-Passphrase!")
    user.save()
    revoked = client.post("/api/auth/refresh", json={"refresh_token": tokens["refresh_token"]})
    assert revoked.status_code == 401


def _forge(claims: dict, key: str | None = None, algorithm: str = "HS256") -> str:
    now = int(time.time())
    payload = {
        "sub": "1",
        "typ": "access",
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": now,
        "exp": now + 300,
        **claims,
    }
    return jwt.encode(payload, key or settings.JWT_SIGNING_KEY, algorithm=algorithm)


@pytest.mark.parametrize(
    ("label", "build"),
    [
        ("signed with the wrong key", lambda: _forge({}, key="x" * 48)),
        ("signed with Django's SECRET_KEY", lambda: _forge({}, key=settings.SECRET_KEY)),
        ("expired", lambda: _forge({"exp": int(time.time()) - 3600})),
        ("wrong issuer", lambda: _forge({"iss": "someone-else"})),
        ("wrong audience", lambda: _forge({"aud": "another-api"})),
        ("unsigned", lambda: jwt.encode({"sub": "1"}, key="", algorithm="none")),
        ("garbage", lambda: "not.a.token"),
    ],
)
def test_forged_or_invalid_tokens_are_rejected(client, make_user, label, build):
    user = make_user("alex")
    token = build().replace('"sub": "1"', f'"sub": "{user.pk}"')
    response = client.get("/api/auth/me", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 401, label


def test_requests_without_credentials_are_rejected(client):
    assert client.get("/api/auth/me").status_code == 401
    assert client.patch("/api/auth/me", json={"bio": "x"}).status_code == 401
    assert client.get("/api/auth/me", headers={"Authorization": "Basic abc"}).status_code == 401


def test_tokens_carry_required_claims(make_user):
    user = make_user("alex", is_staff=True)
    claims = jwt.decode(
        create_token(user),
        settings.JWT_SIGNING_KEY,
        algorithms=["HS256"],
        audience=settings.JWT_AUDIENCE,
        issuer=settings.JWT_ISSUER,
    )
    assert claims["sub"] == str(user.pk)
    assert claims["typ"] == "access"
    assert claims["is_staff"] is True
    assert claims["exp"] - claims["iat"] == settings.JWT_ACCESS_TTL_SECONDS
    assert claims["jti"]
    # The signing key is distinct from SECRET_KEY, so leaking one does not expose the other.
    assert settings.JWT_SIGNING_KEY != settings.SECRET_KEY
    # No personal data rides in the token.
    assert "email" not in claims
    assert "username" not in claims


def test_profile_update_does_not_clobber_concurrent_changes(client, make_user, auth_headers):
    user = make_user("alex", bio="original")
    headers = auth_headers(user)
    # Another request changes a different column between this request's read and write.
    User.objects.filter(pk=user.pk).update(first_name="Changed elsewhere")
    assert client.patch("/api/auth/me", headers=headers, json={"bio": "new bio"}).status_code == 200
    user.refresh_from_db()
    assert (user.bio, user.first_name) == ("new bio", "Changed elsewhere")

"""Authentication for the API: JWT access/refresh tokens and API keys.

Access tokens are verified by django-bolt in Rust before a handler runs
(``auth=[jwt_auth]``); nothing here decodes a token on the request path. API
keys are resolved in Python with one indexed query.

Handlers declare who may call them with a dependency::

    @api.get("/api/things", auth=[jwt_auth])
    async def things(principal: Principal = Depends(require_principal)): ...

    @api.get("/api/profile", auth=[jwt_auth])
    async def profile(user: User = Depends(require_user)): ...
"""

from __future__ import annotations

import asyncio
import secrets
import time
from typing import Any

import jwt
import msgspec
from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password
from django.utils import timezone
from django.utils.crypto import constant_time_compare, salted_hmac
from django_bolt import Request
from django_bolt.exceptions import HTTPException

User = get_user_model()

API_KEY_PREFIX = "bolt_"
API_KEY_HEADER = "x-api-key"
_MAX_API_KEY_LENGTH = 128
_JWT_ALGORITHM = "HS256"

# The project's JWT backend (configured once in settings). It verifies
# `Authorization: Bearer <access token>` in Rust. Refresh tokens are rejected
# because of their `typ` claim; issuer and audience are checked so a token minted
# for another service cannot be replayed against this one.
jwt_auth = settings.BOLT_AUTHENTICATION_CLASSES[0]


class Principal(msgspec.Struct, frozen=True):
    """The authenticated caller of a request."""

    user_id: int
    is_staff: bool = False
    auth_type: str = "jwt"


# --------------------------------------------------------------------------- #
# Tokens
# --------------------------------------------------------------------------- #


def _session_fingerprint(user) -> str:
    """Changes whenever the user's password changes, invalidating refresh tokens."""
    return user.get_session_auth_hash()[:32]


def _encode(user, token_type: str, ttl_seconds: int, extra: dict[str, Any] | None = None) -> str:
    now = int(time.time())
    payload = {
        "sub": str(user.pk),
        "typ": token_type,
        "iss": settings.JWT_ISSUER,
        "aud": settings.JWT_AUDIENCE,
        "iat": now,
        "exp": now + ttl_seconds,
        "jti": secrets.token_urlsafe(16),
        **(extra or {}),
    }
    return jwt.encode(payload, settings.JWT_SIGNING_KEY, algorithm=_JWT_ALGORITHM)


def create_token(user) -> str:
    """Create a short-lived access token for ``user``."""
    return _encode(
        user,
        "access",
        settings.JWT_ACCESS_TTL_SECONDS,
        {"is_staff": bool(user.is_staff), "is_superuser": bool(user.is_superuser)},
    )


def create_refresh_token(user) -> str:
    """Create a refresh token. It can only be exchanged at the refresh endpoint."""
    return _encode(
        user, "refresh", settings.JWT_REFRESH_TTL_SECONDS, {"sfp": _session_fingerprint(user)}
    )


def decode_refresh_token(token: str) -> dict[str, Any]:
    """Validate a refresh token's signature, expiry, issuer, audience and type."""
    try:
        payload = jwt.decode(
            token,
            settings.JWT_SIGNING_KEY,
            algorithms=[_JWT_ALGORITHM],
            issuer=settings.JWT_ISSUER,
            audience=settings.JWT_AUDIENCE,
            options={"require": ["exp", "sub", "iat", "typ"]},
        )
    except jwt.InvalidTokenError:
        raise HTTPException(401, "Invalid or expired refresh token") from None
    if payload.get("typ") != "refresh":
        raise HTTPException(401, "Invalid or expired refresh token")
    return payload


async def user_from_refresh_token(token: str):
    """Return the active user a refresh token belongs to, or raise 401."""
    payload = decode_refresh_token(token)
    try:
        user = await User.objects.filter(pk=int(payload["sub"]), is_active=True).afirst()
    except (TypeError, ValueError):
        user = None
    # A password change rotates the session fingerprint, which revokes every
    # refresh token issued before it without needing a token store.
    if user is None or not constant_time_compare(
        str(payload.get("sfp", "")), _session_fingerprint(user)
    ):
        raise HTTPException(401, "Invalid or expired refresh token")
    return user


# --------------------------------------------------------------------------- #
# API keys
# --------------------------------------------------------------------------- #


def hash_api_key(raw_key: str) -> str:
    """Keyed hash under which an API key is stored and looked up."""
    return salted_hmac("django-lightning.api-key", raw_key, algorithm="sha256").hexdigest()


async def create_api_key(user, name: str = "Default Key", expires_at=None):
    """Create an API key. Returns ``(APIKey, raw_key)``; the raw key is shown only once."""
    from app.models import APIKey

    raw_key = f"{API_KEY_PREFIX}{secrets.token_urlsafe(32)}"
    key = await APIKey.objects.acreate(
        user=user,
        name=name,
        prefix=raw_key[:12],
        key_hash=hash_api_key(raw_key),
        expires_at=expires_at,
    )
    return key, raw_key


def _is_expired(key) -> bool:
    return key.expires_at is not None and key.expires_at <= timezone.now()


async def _legacy_api_key(raw_key: str):
    """Find a key stored with the old slow password hash and upgrade it in place."""
    from app.models import APIKey

    candidates = APIKey.objects.filter(
        prefix=raw_key[:12], is_active=True, key_hash__contains="$"
    ).select_related("user")
    async for candidate in candidates:
        if await asyncio.to_thread(check_password, raw_key, candidate.key_hash):
            candidate.key_hash = hash_api_key(raw_key)
            await candidate.asave(update_fields=["key_hash"])
            return candidate
    return None


async def authenticate_api_key(raw_key: str) -> Principal | None:
    """Resolve an API key to its owner, or ``None`` if it is not valid."""
    from app.models import APIKey

    if not raw_key.startswith(API_KEY_PREFIX) or len(raw_key) > _MAX_API_KEY_LENGTH:
        return None
    key = (
        await APIKey.objects.filter(key_hash=hash_api_key(raw_key), is_active=True)
        .select_related("user")
        .afirst()
    )
    if key is None:
        key = await _legacy_api_key(raw_key)
    if key is None or _is_expired(key) or not key.user.is_active:
        return None
    return Principal(user_id=key.user.pk, is_staff=bool(key.user.is_staff), auth_type="api_key")


# --------------------------------------------------------------------------- #
# Dependencies
# --------------------------------------------------------------------------- #


def _jwt_principal(request: Request) -> Principal | None:
    context = request.context
    if not context:
        return None
    user_id = context.get("user_id")
    if not user_id:
        return None
    try:
        return Principal(user_id=int(user_id), is_staff=bool(context.get("is_staff")))
    except (TypeError, ValueError):
        return None


async def require_principal(request: Request) -> Principal:
    """Dependency: the caller, authenticated by access token or API key (else 401).

    The route must list ``auth=[jwt_auth]`` so the token has already been verified
    in Rust. Staff status comes from the credential and can be up to one access
    token lifetime old; use :func:`require_user` when the decision needs the
    current database state.
    """
    principal = _jwt_principal(request)
    if principal is None:
        raw_key = request.headers.get(API_KEY_HEADER)
        if raw_key:
            principal = await authenticate_api_key(raw_key)
    if principal is None:
        raise HTTPException(
            401,
            "Authentication required: send 'Authorization: Bearer <token>' or 'X-API-Key'.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return principal


async def require_user(request: Request):
    """Dependency: the caller's current, active ``User`` row (else 401)."""
    principal = await require_principal(request)
    user = await User.objects.filter(pk=principal.user_id, is_active=True).afirst()
    if user is None:
        # Deleted or deactivated since the credential was issued.
        raise HTTPException(401, "Account is no longer active.")
    return user


async def require_staff(request: Request):
    """Dependency: the caller's ``User`` row, which must currently be staff (else 403)."""
    user = await require_user(request)
    if not user.is_staff:
        raise HTTPException(403, "Staff privileges required.")
    return user

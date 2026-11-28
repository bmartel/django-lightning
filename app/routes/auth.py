import asyncio

from django.conf import settings
from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import check_password, make_password
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError
from django.db import IntegrityError
from django_bolt import BoltAPI, Depends, rate_limit
from django_bolt.exceptions import HTTPException

from app.auth import (
    create_refresh_token,
    create_token,
    jwt_auth,
    require_user,
    user_from_refresh_token,
)
from app.schemas.auth import LoginIn, RefreshIn, TokenOut, UserCreate, UserOut, UserUpdateIn

User = get_user_model()

# A valid hash of a random password, verified against when the username is
# unknown so the response time does not reveal whether an account exists.
_DUMMY_PASSWORD_HASH: str | None = None


def _dummy_hash() -> str:
    global _DUMMY_PASSWORD_HASH
    if _DUMMY_PASSWORD_HASH is None:
        _DUMMY_PASSWORD_HASH = make_password("timing-equalization-only")
    return _DUMMY_PASSWORD_HASH


def _verify_password(user, raw_password: str) -> bool:
    if user is None:
        check_password(raw_password, _dummy_hash())
        return False
    # Also upgrades the stored hash when the preferred hasher has changed.
    return user.check_password(raw_password)


def _user_out(user) -> UserOut:
    return UserOut(
        id=user.id,
        username=user.username,
        email=user.email,
        bio=user.bio,
        avatar_url=user.avatar_url,
        is_staff=user.is_staff,
    )


def _token_out(user) -> TokenOut:
    return TokenOut(
        access_token=create_token(user),
        refresh_token=create_refresh_token(user),
        expires_in=settings.JWT_ACCESS_TTL_SECONDS,
    )


def register_auth_routes(api: BoltAPI):
    # Credential endpoints are rate limited per client IP in Rust, before any
    # Python runs. Password hashing is deliberately expensive, so an unthrottled
    # login or sign-up endpoint is both a brute-force and a CPU-exhaustion target.
    @api.post(
        "/api/auth/register",
        response_model=UserOut,
        status_code=201,
        tags=["Authentication"],
        summary="Register a new user account",
    )
    @rate_limit(rps=2, burst=10, key="ip")
    async def register(data: UserCreate):
        if not settings.ALLOW_REGISTRATION:
            raise HTTPException(403, "Registration is disabled.")

        # Django's configured password validators (common passwords, similarity to
        # the username/email, numeric-only) go beyond the schema's length bounds.
        candidate = User(username=data.username, email=data.email)
        try:
            await asyncio.to_thread(validate_password, data.password, candidate)
        except ValidationError as exc:
            raise HTTPException(400, "; ".join(exc.messages)) from None

        # Hash off the event loop, then create the row in a single write so a crash
        # cannot leave an account without a password. A uniqueness race is a 400.
        password_hash = await asyncio.to_thread(make_password, data.password)
        try:
            user = await User.objects.acreate(
                username=data.username,
                email=data.email,
                password=password_hash,
                bio=data.bio,
                avatar_url=data.avatar_url,
            )
        except IntegrityError:
            raise HTTPException(400, "Username or email already registered") from None

        return _user_out(user)

    @api.post(
        "/api/auth/login",
        response_model=TokenOut,
        tags=["Authentication"],
        summary="Exchange credentials for access and refresh tokens",
    )
    @rate_limit(rps=5, burst=10, key="ip")
    async def login(credentials: LoginIn):
        user = await User.objects.filter(username=credentials.username).afirst()
        valid = await asyncio.to_thread(_verify_password, user, credentials.password)
        # Deactivated accounts fail exactly like wrong credentials.
        if user is None or not valid or not user.is_active:
            raise HTTPException(401, "Invalid username or password")
        return _token_out(user)

    @api.post(
        "/api/auth/refresh",
        response_model=TokenOut,
        tags=["Authentication"],
        summary="Exchange a refresh token for a new token pair",
    )
    @rate_limit(rps=5, burst=20, key="ip")
    async def refresh(payload: RefreshIn):
        user = await user_from_refresh_token(payload.refresh_token)
        return _token_out(user)

    @api.get(
        "/api/auth/me",
        response_model=UserOut,
        auth=[jwt_auth],
        tags=["Authentication"],
        summary="Get the authenticated user's profile",
    )
    async def get_me(user=Depends(require_user)):
        return _user_out(user)

    @api.patch(
        "/api/auth/me",
        response_model=UserOut,
        auth=[jwt_auth],
        tags=["Authentication"],
        summary="Update the authenticated user's profile",
    )
    async def update_me(payload: UserUpdateIn, user=Depends(require_user)):
        changed = []
        if payload.bio is not None:
            user.bio = payload.bio
            changed.append("bio")
        if payload.avatar_url is not None:
            user.avatar_url = payload.avatar_url
            changed.append("avatar_url")
        if changed:
            # Write only the edited columns so a concurrent change to another
            # field (e.g. a password reset) is not overwritten with stale data.
            await user.asave(update_fields=[*changed, "updated_at"])
        return _user_out(user)

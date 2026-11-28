---
name: django-bolt-auth-security
description: Authentication backends (JWT, API keys, Session), Rust-compiled guards (IsAuthenticated, AllowAny, Requires), dependencies (require_principal, require_user, require_staff, require_tenant_membership), rate limiting, CORS, and security controls for django-bolt.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: security
  tags: [django-bolt, auth, jwt, api-key, guards, permissions, security]
---

# Django-Bolt Auth & Security

## Authentication Architecture

In `config/settings.py`, `BOLT_AUTHENTICATION_CLASSES` configures the default authentication backend for all `django-bolt` routes that do not override `auth=`:

```python
from django_bolt.auth import JWTAuthentication

BOLT_AUTHENTICATION_CLASSES = [
    JWTAuthentication(
        secret=JWT_SIGNING_KEY,
        algorithms=["HS256"],
        issuer=JWT_ISSUER,
        audience=JWT_AUDIENCE,
    )
]
```

Key properties of the starter auth implementation (`config/settings.py` and `app/auth.py`):

- **Rust Token Verification**: `jwt_auth = settings.BOLT_AUTHENTICATION_CLASSES[0]` verifies `Authorization: Bearer <access_token>` (signature, `exp`, `iss`, `aud`, and rejects refresh/ID tokens) in Rust before Python runs.
- **Dedicated Signing Key**: `JWT_SIGNING_KEY` is separate from `SECRET_KEY` (if unset, derived via `salted_hmac("django-lightning.jwt", "signing-key", secret=SECRET_KEY, algorithm="sha256")`) so rotating or leaking one key does not compromise the other.
- **Access & Refresh Tokens**: `create_token(user)` issues short-lived access tokens (`JWT_ACCESS_TTL_SECONDS`, default `900`). `create_refresh_token(user)` issues refresh tokens (`JWT_REFRESH_TTL_SECONDS`, default `1209600`) carrying a session fingerprint (`sfp`) so password changes invalidate existing refresh tokens at `/api/auth/refresh` (`user_from_refresh_token`).
- **Routes Stay Public Without Guards or Auth Dependencies**: `BOLT_AUTHENTICATION_CLASSES` only populates `request.context` when a valid token is sent; routes remain accessible anonymously unless they specify `guards=[...]` or an auth dependency such as `Depends(require_principal)` / `Depends(require_user)`.

## Built-in Auth Backends & Guards (`django_bolt.auth`)

`django_bolt.auth` provides three backends and three Rust-compiled guard primitives (custom guard classes are not supported; database-backed checks belong in `Depends(...)` dependencies):

- Backends:
  - `JWTAuthentication(...)` — HMAC (`secret`), asymmetric (`public_key`), `jwks_url`, `jwks`, `oidc_issuer`, optional `cookie=`, `revoked_token_handler=`.
  - `SessionAuthentication(login_url=..., csrf=True)` — reuses Django sessions (`SessionMiddleware` + `AuthenticationMiddleware`), useful during migrations.
  - `APIKeyAuthentication(api_keys=..., header="x-api-key", key_permissions=...)` — static in-memory key verification in Rust.
- Guards (`guards=[...]`):
  - `IsAuthenticated()` — requires a valid credential (`401` otherwise).
  - `AllowAny()` — explicitly public (overrides global `BOLT_DEFAULT_PERMISSION_CLASSES`).
  - `Requires(claim, *values, all_of=..., none_of=..., message=...)` — evaluates token claims in Rust (`401` if unauthenticated, `403` if the claim check fails). Example: `Requires("is_staff", True)`.

You can also inject the authenticated Django user with `django_bolt.CurrentUser` (or `OptionalCurrentUser`) when using `django_bolt` backends directly.

## Starter Auth Dependencies & API Keys (`app/auth.py`, `app/guards/`)

For routes that accept either JWTs or database-backed API keys, or that require current database state (such as `is_active` or live `is_staff`):

- `require_principal(request) -> Principal`: reads `request.context` (set by `jwt_auth`) or resolves the `X-API-Key` header (`bolt_...`) via `authenticate_api_key` in one indexed query; raises `401` if neither is valid.
- `require_user(request) -> User`: calls `require_principal`, loads the active `User` row from the database, and raises `401` if deactivated or deleted.
- `require_staff(request) -> User`: calls `require_user` and raises `403` if `not user.is_staff`.
- `require_tenant_membership(request) -> TenantMember` (`app/guards/tenant.py`): calls `require_principal`, reads the `X-Tenant-Slug` header (`400` if missing), and loads the caller's `TenantMember` with `.select_related("tenant")`. Returns `404` whether the tenant does not exist or the caller is not a member, preventing tenant-slug enumeration.

```python
from django_bolt import BoltAPI, Depends
from django_bolt.auth import IsAuthenticated, Requires

from app.auth import Principal, jwt_auth, require_principal, require_staff, require_user
from app.guards.tenant import require_tenant_membership
from app.models import TenantMember

api = BoltAPI()


@api.get(
    "/api/claims-only", auth=[jwt_auth], guards=[IsAuthenticated(), Requires("is_staff", True)]
)
async def claims_only(principal: Principal = Depends(require_principal)):
    return {"user_id": principal.user_id}


@api.get("/api/profile", auth=[jwt_auth])
async def profile(user=Depends(require_user)):
    return {"id": user.id, "username": user.username}


@api.delete("/api/admin/action", auth=[jwt_auth])
async def admin_action(staff=Depends(require_staff)):
    return {"acted_by": staff.username}


@api.get("/api/tenant-data", auth=[jwt_auth])
async def tenant_data(membership: TenantMember = Depends(require_tenant_membership)):
    return {"tenant": membership.tenant.slug, "role": membership.role}
```

### API Key Storage (`app/models.py` & `app/auth.py`)

`create_api_key(user, name=...)` generates a `bolt_`-prefixed token, stores only its `prefix` (`raw_key[:12]`) and `key_hash = hash_api_key(raw_key)` (`salted_hmac("django-lightning.api-key", raw_key, algorithm="sha256")`), and returns `(APIKey, raw_key)` once. Fast keyed HMAC-SHA-256 allows a single indexed lookup per request; legacy password-hashed keys are upgraded in place on first verification.

## Rate Limiting, CORS & Production Security Controls

- **Rate Limiting (`@rate_limit`)**: Executed in Rust before Python handlers run. Applied to `/api/auth/register` (`rps=2, burst=10, key="ip"`), `/api/auth/login` (`rps=5, burst=10, key="ip"`), and `/api/auth/refresh` (`rps=5, burst=20, key="ip"`) in `app/routes/auth.py`. Set `TRUSTED_PROXIES` (`BOLT_TRUSTED_PROXIES`) to your reverse proxy IPs/CIDRs so `X-Forwarded-For` is parsed safely instead of letting clients spoof headers or share one bucket.
- **CORS**: Configured globally via `CORS_ALLOWED_ORIGINS` (`CORS_ALLOW_ALL_ORIGINS` is enabled only when `DEBUG` is true and `CORS_ALLOWED_ORIGINS` is empty) or per route via `@cors(origins=[...])` from `django_bolt`.
- **Passwords & Timing Equalization**: `PASSWORD_HASHERS` defaults to `Argon2PasswordHasher`; `AUTH_PASSWORD_VALIDATORS` enforces `min_length=10`; password validation and hashing run off the event loop via `asyncio.to_thread(...)`; login equalizes unknown-username timing with a dummy hash check.
- **Production Boot Guards (`django_lightning/env.py`)**: With `DEBUG` off (`False`), startup fails if `SECRET_KEY` is missing, shorter than 32 chars, has fewer than 8 distinct chars, or matches a placeholder; if `DATABASE_URL` is unset; or if `ALLOWED_HOSTS` contains `*`. `ENABLE_MCP_SERVER` is forced off when `DEBUG` is false.
- **Registration Toggle**: Set `ALLOW_REGISTRATION=0` to disable self-service sign-up at `/api/auth/register` (`403`).
- **Transport & CSP (`config/settings.py`)**: Enforces `SECURE_CSP`, `X_FRAME_OPTIONS = "DENY"`, `SECURE_CONTENT_TYPE_NOSNIFF = True`, `SESSION_COOKIE_HTTPONLY = True`, and (when `not DEBUG`) `SECURE_SSL_REDIRECT`, `SECURE_HSTS_SECONDS`, `SESSION_COOKIE_SECURE`, and `CSRF_COOKIE_SECURE`.

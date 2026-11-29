---
name: django-bolt-migration
description: Incremental strangler migration playbook for moving existing Django, DRF, Django Ninja, and FastAPI applications onto django-bolt and django-lightning.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: migration
  tags: [migration, strangler-pattern, fastapi, drf, django-ninja, django-bolt]
---

# Migrating Existing Applications to Django-Bolt & Django-Lightning

For the full end-to-end migration guide, see [docs/MIGRATING.md](../../../docs/MIGRATING.md). This skill covers the verified strangler workflow and core concept mappings.

## Incremental Strangler Migration (Existing Django / DRF / Ninja Projects)

You do not have to rewrite an application all at once. `django-bolt` can sit in front of an existing Django `URLconf` and forward unmatched requests to Django, DRF, and Django admin unchanged:

1. **Add the `django_lightning` package with the `create-django-bolt` binary**, from the directory containing `manage.py`:
   ```bash
   create-django-bolt adopt              # writes vendor/django-lightning/ (add --no-rust to skip the Rust engine)
   uv add ./vendor/django-lightning      # or pip install / poetry add; pulls in django-bolt and msgspec
   ```
   Installing compiles the Rust engine (needs a Rust toolchain). Update later with `create-django-bolt adopt --force`.

2. **Add to `INSTALLED_APPS` and migrate**:
   Add `"django_bolt"` and `"django_lightning"` to `INSTALLED_APPS` in your settings module, then run:
   ```bash
   uv run manage.py migrate
   ```

3. **Generate the `BoltAPI` entrypoint (`lightning_init`)**:
   ```bash
   uv run manage.py lightning_init
   ```
   This writes `api.py` next to your settings module with:
   - `register_health_routes(api)` (`/health/live`, `/health/ready`, `/health`)
   - `api.mount_django("/")` at the bottom so every existing Django view, DRF endpoint, and `/admin/` route keeps working under `uv run manage.py runbolt`.

4. **Audit the project (`lightning_doctor`)**:
   ```bash
   uv run manage.py lightning_doctor
   # Use --strict in CI or --json for machine-readable output
   ```
   `lightning_doctor` checks Django version (>= 6.0), `INSTALLED_APPS`, native extension availability, database pooling (`CONN_MAX_AGE=0` with `OPTIONS["pool"]` or PgBouncer), custom field converters, composite primary keys, sync/async/DRF URL counts, sync-only middleware, and production settings.

5. **Run under `runbolt`**:
   ```bash
   uv run manage.py runbolt --dev
   ```
   Never serve the project with `uvicorn`, `gunicorn`, `daphne`, or `hypercorn`.

6. **Port endpoints one at a time (hottest paths first)**:
   - Scaffold CRUD for an existing migrated model:
     ```bash
     uv run manage.py generate_resource app_label.ModelName
     ```
     This generates `schemas/<model>.py`, `routes/<model>.py` (using `native_json_response`, `native_object_response`, keyset pagination, and `IsAuthenticated()`), and `tests/test_<model>_api.py`.
   - Or add individual handlers in `api.py` / route modules using `django_lightning.native.native_json_response(queryset)` for read-heavy querysets.
   - To share existing Django session logins during transition, configure `SessionAuthentication` in `BOLT_AUTHENTICATION_CLASSES` (or per route with `auth=[SessionAuthentication()]`).

## Concept Equivalence Reference

### From Django REST Framework (DRF) / Django Ninja

| Existing Concept | Django-Bolt / Django-Lightning Equivalent |
| --- | --- |
| `APIView` / `@api_view` / `NinjaAPI` | `api = BoltAPI()`, `@api.get(...)`, `Router` (`api.include_router(...)`), `api.mount(...)` |
| `ModelSerializer` / `ninja.Schema` | `msgspec.Struct` or `django_bolt.serializers.Serializer` (`@field_validator`, `@model_validator`) |
| `Sync ORM` / `sync_to_async` | Async ORM (`afirst`, `acreate`, `aupdate`, `adelete`, `acount`, `aexists`) or `native_json_response` |
| `permission_classes` / `HttpBearer` | `auth=[JWTAuthentication(...)]` / `SessionAuthentication()`, `guards=[IsAuthenticated(), Requires(...)]`, `Depends(...)` |
| `APIException` | `django_bolt.exceptions.HTTPException(status_code, detail)` |
| `APIClient` | `django_bolt.testing.TestClient` / `AsyncTestClient` (use `@pytest.mark.django_db(transaction=True)`) |

### From FastAPI

| FastAPI Concept | Django-Bolt Equivalent |
| --- | --- |
| `app = FastAPI()` | `api = BoltAPI(lifespan=...)` (uses `lifespan=` async context manager, not `@app.on_event`) |
| `pydantic.BaseModel` | `msgspec.Struct` or `django_bolt.serializers.Serializer` |
| `Query`, `Path`, `Header`, `Cookie`, `Form`, `File`, `Body` | `django_bolt.param_functions.*` with `typing.Annotated[...]` |
| `Depends(...)` | `Depends(...)` (`django_bolt` / `django_bolt.param_functions`) |
| `StreamingResponse` | `django_bolt.StreamingResponse` or `django_bolt.EventSourceResponse` |
| `uvicorn main:app` | `uv run manage.py runbolt --dev` / `--processes N` |

## Example: Ported Authenticated Handler

```python
import msgspec
from django_bolt import BoltAPI, Depends
from django_bolt.auth import IsAuthenticated
from django_bolt.exceptions import HTTPException

from app.auth import jwt_auth, require_user
from app.models import Tenant
from django_lightning.native import native_json_response

api = BoltAPI()


class TenantIn(msgspec.Struct):
    name: str
    slug: str


@api.get("/api/tenants/fast", auth=[jwt_auth], guards=[IsAuthenticated()])
async def list_tenants_fast(limit: int = 50):
    qs = Tenant.objects.order_by("id").values("id", "name", "slug")[: max(1, min(limit, 200))]
    return await native_json_response(qs)


@api.post("/api/tenants/fast", auth=[jwt_auth], status_code=201)
async def create_tenant_fast(payload: TenantIn, user=Depends(require_user)):
    if not payload.slug.strip():
        raise HTTPException(400, "Slug is required")
    tenant = await Tenant.objects.acreate(name=payload.name.strip(), slug=payload.slug.strip())
    return {"id": tenant.id, "name": tenant.name, "slug": tenant.slug, "owner_id": user.id}
```

## Schema & Data Migrations During Rollout

- **DDL (`makemigrations` / `migrate`)**: Keep schema changes non-blocking and pre-rollout (use `AddIndexConcurrently` with `atomic = False` on large PostgreSQL tables).
- **Large Data Backfills (`BaseAsyncMigration` + `RunAsyncMigration`)**:

```python
from django.db import migrations

from django_lightning.async_migrations import RunAsyncMigration


class Migration(migrations.Migration):
    atomic = False
    dependencies = [("django_lightning", "0001_initial")]
    operations = [RunAsyncMigration("0001_example_backfill", sync=False)]
```

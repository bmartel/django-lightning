from asgiref.sync import sync_to_async
from django.db import IntegrityError, transaction
from django_bolt import BoltAPI, Depends
from django_bolt.exceptions import HTTPException

from app.auth import Principal, jwt_auth, require_principal, require_user
from app.models import Tenant, TenantMember
from app.schemas.tenant import TenantCreate, TenantOut

# Upper bound on memberships returned in one response.
MAX_TENANTS_PER_RESPONSE = 200


def _create_tenant_with_owner(name: str, slug: str, user) -> Tenant:
    """Create a tenant and its owner membership atomically (both rows or neither)."""
    with transaction.atomic():
        tenant = Tenant.objects.create(name=name, slug=slug)
        TenantMember.objects.create(tenant=tenant, user=user, role=TenantMember.ROLE_OWNER)
    return tenant


def register_tenant_routes(api: BoltAPI):
    @api.post(
        "/api/tenants",
        response_model=TenantOut,
        status_code=201,
        auth=[jwt_auth],
        tags=["Tenants"],
        summary="Create a tenant owned by the caller",
    )
    async def create_tenant(payload: TenantCreate, user=Depends(require_user)):
        # A concurrent request racing on the same slug loses the unique constraint
        # and gets a clean 400; the transaction guarantees no orphan tenant.
        try:
            tenant = await sync_to_async(_create_tenant_with_owner)(
                payload.name.strip(), payload.slug, user
            )
        except IntegrityError:
            raise HTTPException(400, "Tenant slug already taken.") from None

        return TenantOut(
            id=tenant.id, name=tenant.name, slug=tenant.slug, role=TenantMember.ROLE_OWNER
        )

    @api.get(
        "/api/tenants",
        response_model=list[TenantOut],
        auth=[jwt_auth],
        tags=["Tenants"],
        summary="List the caller's tenant memberships",
    )
    async def list_tenants(principal: Principal = Depends(require_principal)):
        memberships = (
            TenantMember.objects.filter(user_id=principal.user_id, user__is_active=True)
            .order_by("tenant__name", "tenant_id")
            .values_list("tenant_id", "tenant__name", "tenant__slug", "role")[
                :MAX_TENANTS_PER_RESPONSE
            ]
        )
        return [
            TenantOut(id=tenant_id, name=name, slug=slug, role=role)
            async for tenant_id, name, slug, role in memberships
        ]

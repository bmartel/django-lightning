"""Tenant scoping for multi-tenant endpoints."""

from django_bolt import Request
from django_bolt.exceptions import HTTPException

from app.auth import require_principal
from app.models import TenantMember

TENANT_HEADER = "x-tenant-slug"


async def require_tenant_membership(request: Request) -> TenantMember:
    """Dependency: the caller's membership in the tenant named by ``X-Tenant-Slug``.

    Returns the ``TenantMember`` (with ``tenant`` loaded) so handlers can scope
    queries with ``membership.tenant_id`` and check ``membership.role``.

    A tenant the caller does not belong to is reported exactly like one that does
    not exist, so the endpoint cannot be used to discover other tenants' slugs.
    """
    principal = await require_principal(request)

    slug = (request.headers.get(TENANT_HEADER) or "").strip()
    if not slug:
        raise HTTPException(400, "Header 'X-Tenant-Slug' is required.")

    membership = (
        await TenantMember.objects.filter(tenant__slug=slug, user_id=principal.user_id)
        .select_related("tenant")
        .afirst()
    )
    if membership is None:
        raise HTTPException(404, "Tenant not found.")
    return membership

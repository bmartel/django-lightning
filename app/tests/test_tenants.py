import pytest
from django.contrib.auth import get_user_model
from django_bolt import BoltAPI, Depends
from django_bolt.testing import TestClient

from app.auth import jwt_auth
from app.guards.tenant import require_tenant_membership
from app.models import Tenant, TenantMember

User = get_user_model()

pytestmark = pytest.mark.django_db(transaction=True)


def test_tenant_creation_and_listing(client, make_user, auth_headers):
    headers = auth_headers(make_user("tenantowner"))

    created = client.post(
        "/api/tenants",
        json={"name": "  Acme Workspace ", "slug": "acme-workspace"},
        headers=headers,
    )
    assert created.status_code == 201
    assert created.json() == {
        "id": created.json()["id"],
        "name": "Acme Workspace",
        "slug": "acme-workspace",
        "role": "OWNER",
    }

    listed = client.get("/api/tenants", headers=headers)
    assert listed.status_code == 200
    assert [item["slug"] for item in listed.json()] == ["acme-workspace"]


@pytest.mark.parametrize(
    "payload",
    [
        {"name": "", "slug": "ok-slug"},
        {"name": "n" * 256, "slug": "ok-slug"},
        {"name": "Fine", "slug": ""},
        {"name": "Fine", "slug": "a"},
        {"name": "Fine", "slug": "Has Spaces"},
        {"name": "Fine", "slug": "UPPER"},
        {"name": "Fine", "slug": "-leading"},
        {"name": "Fine", "slug": "trailing-"},
        {"name": "Fine", "slug": "double--dash"},
        {"name": "Fine", "slug": "../../etc/passwd"},
        {"name": "Fine", "slug": "s" * 64},
        {"name": "Fine"},
    ],
)
def test_tenant_creation_validates_input(client, make_user, auth_headers, payload):
    response = client.post("/api/tenants", json=payload, headers=auth_headers(make_user("owner")))
    assert response.status_code in (400, 422), response.text
    assert not Tenant.objects.exists()


def test_duplicate_slug_is_a_clean_error_without_orphans(client, make_user, auth_headers):
    first = auth_headers(make_user("first"))
    second = auth_headers(make_user("second"))
    assert (
        client.post("/api/tenants", json={"name": "A", "slug": "taken"}, headers=first).status_code
        == 201
    )

    clash = client.post("/api/tenants", json={"name": "B", "slug": "taken"}, headers=second)
    assert clash.status_code == 400
    assert Tenant.objects.count() == 1
    assert TenantMember.objects.count() == 1


def test_tenants_are_isolated_between_users(client, make_user, auth_headers):
    alice = auth_headers(make_user("alice"))
    bob = auth_headers(make_user("bob"))
    client.post("/api/tenants", json={"name": "Alice Co", "slug": "alice-co"}, headers=alice)
    client.post("/api/tenants", json={"name": "Bob Co", "slug": "bob-co"}, headers=bob)

    assert [t["slug"] for t in client.get("/api/tenants", headers=alice).json()] == ["alice-co"]
    assert [t["slug"] for t in client.get("/api/tenants", headers=bob).json()] == ["bob-co"]
    assert client.get("/api/tenants").status_code == 401
    assert client.post("/api/tenants", json={"name": "X", "slug": "xx"}).status_code == 401


def test_tenant_membership_dependency_does_not_reveal_other_tenants(make_user, auth_headers):
    api = BoltAPI()

    @api.get("/scoped", auth=[jwt_auth])
    async def scoped(membership: TenantMember = Depends(require_tenant_membership)):
        return {"tenant": membership.tenant.slug, "role": membership.role}

    client = TestClient(api)
    alice = make_user("alice")
    bob = make_user("bob")
    tenant = Tenant.objects.create(name="Alice Co", slug="alice-co")
    TenantMember.objects.create(tenant=tenant, user=alice, role=TenantMember.ROLE_OWNER)

    member = client.get("/scoped", headers={**auth_headers(alice), "X-Tenant-Slug": "alice-co"})
    assert member.status_code == 200
    assert member.json() == {"tenant": "alice-co", "role": "OWNER"}

    # A real tenant the caller is not in looks exactly like one that does not exist.
    outsider = client.get("/scoped", headers={**auth_headers(bob), "X-Tenant-Slug": "alice-co"})
    missing = client.get(
        "/scoped", headers={**auth_headers(bob), "X-Tenant-Slug": "no-such-tenant"}
    )
    assert outsider.status_code == missing.status_code == 404
    assert outsider.json() == missing.json()

    assert client.get("/scoped", headers=auth_headers(alice)).status_code == 400
    assert client.get("/scoped", headers={"X-Tenant-Slug": "alice-co"}).status_code == 401

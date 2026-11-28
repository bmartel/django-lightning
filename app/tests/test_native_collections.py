"""Native collection endpoints: authorization, scoping, field exposure, pagination."""

import pytest
from django_bolt import BoltAPI
from django_bolt.auth import AllowAny, IsAuthenticated
from django_bolt.testing import TestClient

from app.auth import jwt_auth
from app.models import APIKey, Tenant, TenantMember, User
from django_lightning.collections import register_native_collection, resolve_model

pytestmark = pytest.mark.django_db(transaction=True)


def test_user_directory_is_staff_only(client, make_user, auth_headers):
    member = make_user("member")
    staff = make_user("staffer", is_staff=True)

    assert client.get("/api/native/users").status_code == 401
    # An ordinary signed-in user must not be able to enumerate accounts.
    assert client.get("/api/native/users", headers=auth_headers(member)).status_code == 403

    response = client.get("/api/native/users", headers=auth_headers(staff))
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    rows = response.json()
    assert {row["username"] for row in rows} == {"member", "staffer"}
    # Only the explicitly listed columns are returned.
    assert set(rows[0]) == {"id", "username", "email", "is_staff", "is_active", "date_joined"}


def test_tenant_collection_is_scoped_to_the_caller(client, make_user, auth_headers):
    alice, bob = make_user("alice"), make_user("bob")
    for owner, slug in ((alice, "alice-co"), (bob, "bob-co"), (alice, "alice-two")):
        tenant = Tenant.objects.create(name=slug.title(), slug=slug)
        TenantMember.objects.create(tenant=tenant, user=owner)

    alice_rows = client.get("/api/native/tenants", headers=auth_headers(alice)).json()
    bob_rows = client.get("/api/native/tenants", headers=auth_headers(bob)).json()
    assert {row["slug"] for row in alice_rows} == {"alice-co", "alice-two"}
    assert {row["slug"] for row in bob_rows} == {"bob-co"}
    assert client.get("/api/native/tenants").status_code == 401


@pytest.fixture
def staff_headers(make_user, auth_headers):
    return auth_headers(make_user("admin", is_staff=True))


def _client_for(**kwargs):
    api = BoltAPI()
    register_native_collection(api, "/items", auth=[jwt_auth], **kwargs)
    return TestClient(api)


def test_keyset_pagination_walks_every_row_exactly_once(make_user, staff_headers):
    for i in range(7):
        make_user(f"user{i}")
    client = _client_for(model=User, fields=["id", "username"])

    seen, cursor, pages = [], None, 0
    while True:
        url = "/items?limit=3" + (f"&after={cursor}" if cursor else "")
        response = client.get(url, headers=staff_headers)
        assert response.status_code == 200
        rows = response.json()
        seen += [row["id"] for row in rows]
        pages += 1
        cursor = response.headers.get("x-next-cursor")
        if cursor is None:
            break
        assert cursor == str(rows[-1]["id"])
    assert seen == sorted(User.objects.values_list("id", flat=True))
    assert len(seen) == len(set(seen)) == 8
    assert pages == 3

    # The legacy integer parameter keeps working.
    legacy = client.get(f"/items?limit=2&after_id={seen[1]}", headers=staff_headers).json()
    assert [row["id"] for row in legacy] == seen[2:4]


def test_page_size_is_clamped_and_cursors_are_validated(make_user, staff_headers):
    for i in range(5):
        make_user(f"user{i}")
    client = _client_for(model=User, fields=["id"], default_limit=2, max_limit=4)

    assert len(client.get("/items", headers=staff_headers).json()) == 2
    assert len(client.get("/items?limit=1000000", headers=staff_headers).json()) == 4
    assert len(client.get("/items?limit=0", headers=staff_headers).json()) == 1
    assert len(client.get("/items?limit=-5", headers=staff_headers).json()) == 1
    assert client.get("/items?after=not-a-number", headers=staff_headers).status_code == 400
    assert client.get("/items?after=1%20OR%201=1", headers=staff_headers).status_code == 400
    assert client.get("/items?limit=abc", headers=staff_headers).status_code in (400, 422)


def test_envelope_mode(make_user, staff_headers):
    for i in range(3):
        make_user(f"user{i}")
    client = _client_for(model=User, fields=["id"], envelope=True)

    first = client.get("/items?limit=2", headers=staff_headers).json()
    assert len(first["items"]) == 2
    assert first["next_cursor"] == first["items"][-1]["id"]

    last = client.get(f"/items?limit=2&after={first['next_cursor']}", headers=staff_headers).json()
    assert len(last["items"]) == 2
    final = client.get(f"/items?limit=2&after={last['next_cursor']}", headers=staff_headers).json()
    assert final == {"items": [], "next_cursor": None}


def test_default_fields_never_include_credentials(make_user, staff_headers):
    owner = make_user("owner")
    APIKey.objects.create(user=owner, name="k", prefix="bolt_abc", key_hash="h" * 64)

    users = _client_for(model=User).get("/items", headers=staff_headers).json()
    assert "password" not in users[0]
    assert "email" in users[0]

    keys = _client_for(model=APIKey).get("/items", headers=staff_headers).json()
    assert "key_hash" not in keys[0]
    assert keys[0]["prefix"] == "bolt_abc"

    excluded = (
        _client_for(model=User, exclude=["email"]).get("/items", headers=staff_headers).json()
    )
    assert "email" not in excluded[0]


def test_collections_are_closed_unless_opened_deliberately(make_user, auth_headers):
    member_headers = auth_headers(make_user("member"))

    default = _client_for(model=Tenant)
    assert default.get("/items").status_code == 401
    assert default.get("/items", headers=member_headers).status_code == 403

    signed_in = _client_for(model=Tenant, guards=[IsAuthenticated()])
    assert signed_in.get("/items").status_code == 401
    assert signed_in.get("/items", headers=member_headers).status_code == 200

    public = _client_for(model=Tenant, guards=[AllowAny()])
    assert public.get("/items").status_code == 200


def test_registration_rejects_invalid_configuration():
    api = BoltAPI()
    with pytest.raises(ValueError, match="no field"):
        register_native_collection(api, "/a", User, fields=["nope"])
    with pytest.raises(ValueError, match="default_limit"):
        register_native_collection(api, "/b", User, default_limit=50, max_limit=10)
    with pytest.raises(LookupError):
        register_native_collection(api, "/c", "definitely_not_a_model")


def test_model_references_resolve():
    assert resolve_model(User) is User
    assert resolve_model("app.User") is User
    assert resolve_model("tenantmember") is TenantMember
    with pytest.raises(LookupError, match="ambiguous"):
        # Both app.User... is unique, but 'asyncmigration' style collisions are reported;
        # simulate with a name shared by two installed models.
        from unittest import mock

        with mock.patch("django_lightning.collections.apps.get_models", return_value=[User, User]):
            resolve_model("user")


def test_demoted_or_deactivated_staff_lose_the_user_directory_immediately(
    client, make_user, auth_headers
):
    staff = make_user("staffer", is_staff=True)
    headers = auth_headers(staff)  # token still carries is_staff=true
    assert client.get("/api/native/users", headers=headers).status_code == 200

    User.objects.filter(pk=staff.pk).update(is_staff=False)
    assert client.get("/api/native/users", headers=headers).status_code == 403

    User.objects.filter(pk=staff.pk).update(is_staff=True, is_active=False)
    assert client.get("/api/native/users", headers=headers).status_code == 401


def test_deactivated_members_see_no_tenants(client, make_user, auth_headers):
    member = make_user("member")
    tenant = Tenant.objects.create(name="Co", slug="co")
    TenantMember.objects.create(tenant=tenant, user=member)
    headers = auth_headers(member)
    assert len(client.get("/api/native/tenants", headers=headers).json()) == 1
    assert len(client.get("/api/tenants", headers=headers).json()) == 1

    User.objects.filter(pk=member.pk).update(is_active=False)
    assert client.get("/api/native/tenants", headers=headers).json() == []
    assert client.get("/api/tenants", headers=headers).json() == []


def test_authorize_hook_runs_before_any_query(make_user, staff_headers):
    from django_bolt.exceptions import HTTPException

    calls = []

    async def deny_on_tuesdays(request):
        calls.append(request.path)
        raise HTTPException(403, "Not today.")

    client = _client_for(model=User, fields=["id"], authorize=deny_on_tuesdays)
    response = client.get("/items", headers=staff_headers)
    assert response.status_code == 403
    assert calls == ["/items"]

    allowed = _client_for(model=User, fields=["id"], authorize=lambda request: None)
    assert allowed.get("/items", headers=staff_headers).status_code == 200


def test_string_primary_keys_round_trip_through_the_cursor_header(staff_headers):
    from urllib.parse import unquote

    from tests.sampleapp.models import Label

    codes = ["a", 'b"q', "c\\d", "caf\u00e9", "e f", "g&h=i", "z/last"]
    Label.objects.bulk_create(Label(code=code) for code in codes)
    client = _client_for(model=Label, fields=["code"])

    seen, cursor = [], None
    for _ in range(len(codes) + 2):  # bounded: a broken cursor must not loop forever
        params = {"limit": 2, **({"after": cursor} if cursor is not None else {})}
        response = client.get("/items", params=params, headers=staff_headers)
        assert response.status_code == 200
        seen += [row["code"] for row in response.json()]
        header = response.headers.get("x-next-cursor")
        if header is None:
            break
        cursor = unquote(header)
        # The decoded cursor is exactly the last key returned.
        assert cursor == seen[-1]
    assert seen == sorted(codes)

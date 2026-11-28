"""Native fast-path collection endpoints for this project.

``register_native_collection`` turns a model into a keyset-paginated list endpoint
executed and serialized by the Rust engine. It is closed by default: without
explicit guards only authenticated staff can call it, because a list endpoint
exposes every row of the table to whoever is allowed in.

For endpoints with their own filtering or shape, build the queryset in a normal
handler and return ``await native_json_response(queryset)`` instead.
"""

from django_bolt import BoltAPI, Request
from django_bolt.auth import IsAuthenticated

from app.auth import jwt_auth, require_staff
from app.models import Tenant, User
from django_lightning.collections import register_native_collection


def _own_tenants(request: Request) -> dict:
    """Row scope: only tenants the caller is a member of, while their account is active."""
    return {
        "members__user_id": int(request.context["user_id"]),
        "members__user__is_active": True,
    }


def register_native_routes(api: BoltAPI) -> None:
    # Staff-only directory of accounts. The guard rejects non-staff tokens in Rust;
    # `authorize` then confirms against the database that the caller is still an
    # active staff member, so a demotion or deactivation takes effect immediately
    # rather than when the access token expires. The field list is explicit, so
    # adding a column to the model never widens what this endpoint returns.
    register_native_collection(
        api,
        "/api/native/users",
        User,
        fields=["id", "username", "email", "is_staff", "is_active", "date_joined"],
        auth=[jwt_auth],
        authorize=require_staff,
    )

    # Any signed-in user, but each caller only sees their own tenants.
    register_native_collection(
        api,
        "/api/native/tenants",
        Tenant,
        fields=["id", "name", "slug", "created_at"],
        auth=[jwt_auth],
        guards=[IsAuthenticated()],
        scope=_own_tenants,
    )

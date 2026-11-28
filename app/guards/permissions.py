"""Authorization dependencies.

django-bolt's own guards (``IsAuthenticated()``, ``Requires("is_staff", True)``)
are evaluated in Rust from the token's claims and are the fastest option when a
claim is enough. The dependencies below are for decisions that need the database
or that must also accept API keys::

    @api.delete("/api/things/{thing_id}", auth=[jwt_auth])
    async def delete_thing(thing_id: int, staff = Depends(require_staff)): ...
"""

from app.auth import require_principal, require_staff, require_user

__all__ = ["require_principal", "require_staff", "require_user"]

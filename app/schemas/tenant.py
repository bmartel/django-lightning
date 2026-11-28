from typing import Annotated

import msgspec

TenantName = Annotated[str, msgspec.Meta(min_length=1, max_length=255)]
# Lowercase URL-safe identifier; it appears in headers and URLs.
TenantSlug = Annotated[
    str, msgspec.Meta(min_length=2, max_length=63, pattern=r"^[a-z0-9]+(?:-[a-z0-9]+)*$")
]


class TenantCreate(msgspec.Struct):
    name: TenantName
    slug: TenantSlug


class TenantOut(msgspec.Struct):
    id: int
    name: str
    slug: str
    role: str = "OWNER"

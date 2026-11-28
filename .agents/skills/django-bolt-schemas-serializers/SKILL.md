---
name: django-bolt-schemas-serializers
description: Data validation and serialization in django-bolt using msgspec.Struct and Serializers, field validators, model validators, UNSET partial updates, and read/write rules.
compatibility: Agentic coding assistants building web applications with django-bolt.
metadata:
  category: validation
  tags: [django-bolt, msgspec, serializers, validation, structs]
---

# Django-Bolt Schemas & Serializers

## `msgspec.Struct` vs `Serializer`

| Feature | `msgspec.Struct` | `django_bolt.serializers.Serializer` |
| --- | --- | --- |
| Best used for | Request/response DTOs, typed config (`EnvSettings`) | Input payloads needing custom Python validation or `write_only`/`read_only` rules |
| Decoding & validation | C-accelerated `msgspec` type and `Meta` constraint checks | `msgspec.Struct` decoding followed by custom Python validators |
| Custom validators | Not built in | `@field_validator`, `@model_validator`, `@computed_field` |

## Using `msgspec.Struct`

Use `typing.Annotated` with `msgspec.Meta` to enforce length bounds, numeric ranges, and regex patterns during decoding before handler code runs:

```python
from typing import Annotated

import msgspec
from msgspec import UNSET, UnsetType


class UserDTO(msgspec.Struct):
    id: int
    username: Annotated[str, msgspec.Meta(min_length=3, max_length=150, pattern=r"^[\w.@+-]+$")]
    email: str
    tags: list[str] = msgspec.field(default_factory=list)


class UserPatch(msgspec.Struct, kw_only=True, forbid_unknown_fields=True):
    """Distinguish omitted fields (UNSET) from explicit null/empty values."""

    bio: Annotated[str, msgspec.Meta(max_length=500)] | None | UnsetType = UNSET
    avatar_url: Annotated[str, msgspec.Meta(max_length=200)] | None | UnsetType = UNSET
```

When applying a `PATCH` payload generated with `UNSET` defaults (as produced by `manage.py generate_resource`), extract only sent fields with:

```python
import msgspec


def sent_fields(payload: msgspec.Struct) -> dict[str, object]:
    return {
        name: value
        for name, value in msgspec.structs.asdict(payload).items()
        if value is not msgspec.UNSET
    }
```

## Using `django_bolt.serializers.Serializer`

Subclass `Serializer` when you need `@field_validator`, `@model_validator`, `@computed_field`, or `Config` (`write_only`, `read_only`). See `app/schemas/auth.py` for the starter project's `LoginIn`, `UserCreate`, and `UserUpdateIn` serializers.

```python
from typing import Annotated

import msgspec
from django_bolt.serializers import Serializer, field_validator, model_validator


class UserCreateSerializer(Serializer):
    username: str
    email: str
    password: Annotated[str, msgspec.Meta(min_length=10, max_length=128)]
    confirm_password: str

    class Config:
        write_only = {"password", "confirm_password"}

    @field_validator("email")
    def validate_email(self, value: str) -> str:
        if "@" not in value:
            raise ValueError("Email must contain '@'")
        return value.lower().strip()

    @model_validator
    def validate_passwords_match(self):
        if self.password != self.confirm_password:
            raise ValueError("Passwords do not match")
        return self
```

Note on `@field_validator`: `Serializer` accepts either an instance-style signature `def validate_email(self, value: str) -> str:` or `@classmethod` with `cls`. A `@model_validator` method receives `self` and cannot be a `@classmethod` or `@staticmethod`.

## Aligning Schemas with Query Selection

Match output `msgspec.Struct` fields to ORM `.only()` or `.values()` selections so unused `TEXT`, `JSONB`, or `BYTEA` columns are never fetched from the database:

```python
import msgspec
from app.models import User


class UserProfileDTO(msgspec.Struct):
    id: int
    username: str
    email: str


async def get_profile(user_id: int) -> UserProfileDTO | None:
    row = await User.objects.filter(id=user_id).values("id", "username", "email").afirst()
    if row is None:
        return None
    return UserProfileDTO(**row)
```

For read-heavy JSON endpoints backed by a `QuerySet`, `django_lightning.native.native_json_response(queryset)` and `native_object_response(queryset)` bypass Python struct instantiation and encode database rows straight to JSON bytes in Rust (with automatic ORM fallback).

## Typed Environment Settings (`EnvSettings`)

Project environment variables are declared as a `msgspec.Struct` subclass (`app.config.EnvSettings` extending `django_lightning.env.BaseEnvSettings`) and loaded once in `config/settings.py` via `EnvSettings.load_from_env(base_dir=BASE_DIR)`.

from typing import Annotated

import msgspec
from django.core.exceptions import ValidationError
from django.core.validators import URLValidator, validate_email
from django_bolt.serializers import Serializer, field_validator

# Length limits are enforced by msgspec while decoding, before any Python code
# runs, so oversized input is rejected cheaply.
Username = Annotated[str, msgspec.Meta(min_length=3, max_length=150, pattern=r"^[\w.@+-]+$")]
Password = Annotated[str, msgspec.Meta(min_length=10, max_length=128)]
LoginPassword = Annotated[str, msgspec.Meta(min_length=1, max_length=128)]
Bio = Annotated[str, msgspec.Meta(max_length=500)]
AvatarURL = Annotated[str, msgspec.Meta(max_length=200)]

_validate_http_url = URLValidator(schemes=["http", "https"])


def _clean_avatar_url(value: str) -> str:
    value = value.strip()
    if not value:
        return ""
    try:
        _validate_http_url(value)
    except ValidationError:
        raise ValueError("Avatar URL must be a valid http:// or https:// URL") from None
    return value


class LoginIn(Serializer):
    username: Annotated[str, msgspec.Meta(min_length=1, max_length=150)]
    password: LoginPassword

    @field_validator("username")
    def validate_username(self, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Username cannot be empty")
        return value


class RefreshIn(msgspec.Struct):
    refresh_token: Annotated[str, msgspec.Meta(min_length=1, max_length=4096)]


class TokenOut(msgspec.Struct):
    access_token: str
    token_type: str = "bearer"  # noqa: S105 - OAuth token type label, not a credential
    expires_in: int = 0
    refresh_token: str = ""


class UserOut(msgspec.Struct):
    id: int
    username: str
    email: str
    bio: str = ""
    avatar_url: str = ""
    is_staff: bool = False


class UserUpdateIn(Serializer):
    bio: Bio | None = None
    avatar_url: AvatarURL | None = None

    @field_validator("bio")
    def validate_bio(self, value: str | None) -> str | None:
        return None if value is None else value.strip()

    @field_validator("avatar_url")
    def validate_avatar_url(self, value: str | None) -> str | None:
        return None if value is None else _clean_avatar_url(value)


class UserCreate(Serializer):
    username: Username
    email: Annotated[str, msgspec.Meta(min_length=3, max_length=254)]
    password: Password
    bio: Bio = ""
    avatar_url: AvatarURL = ""

    @field_validator("username")
    def validate_username(self, value: str) -> str:
        return value.strip()

    @field_validator("email")
    def validate_email_address(self, value: str) -> str:
        value = value.strip().lower()
        try:
            validate_email(value)
        except ValidationError:
            raise ValueError("Invalid email address") from None
        return value

    @field_validator("password")
    def validate_password(self, value: str) -> str:
        if not value.strip():
            raise ValueError("Password cannot be whitespace only")
        return value

    @field_validator("bio")
    def validate_bio(self, value: str) -> str:
        return value.strip()

    @field_validator("avatar_url")
    def validate_avatar_url(self, value: str) -> str:
        return _clean_avatar_url(value)

"""Typed environment settings.

Declare settings as fields on a ``msgspec.Struct`` subclass and load them once::

    class EnvSettings(BaseEnvSettings, kw_only=True):
        SECRET_KEY: str = ""
        DEBUG: bool = False
        ALLOWED_HOSTS: list[str] = msgspec.field(default_factory=list)
        SENTRY_DSN: str = ""

    env = EnvSettings.load_from_env(base_dir=BASE_DIR)

Values come from the process environment, then from an optional ``.env`` file
(the environment wins). Strings are coerced to each field's declared type and the
result is validated, so a malformed value fails at startup with a clear message
instead of surfacing later as a confusing runtime error.

Production safety rules are enforced here rather than left to convention:
``DEBUG`` is off unless explicitly enabled, a missing or placeholder
``SECRET_KEY`` refuses to boot outside debug mode, and ``ALLOWED_HOSTS`` never
defaults to a wildcard.
"""

from __future__ import annotations

import contextlib
import os
import secrets
import typing
from pathlib import Path
from typing import Any

import msgspec

# Publicly known placeholder shipped in older versions of this project.
# A known-bad value kept so it can be rejected; not a credential in use.
INSECURE_SECRET_KEY = "django-insecure-change-this-secret-key-in-production-1234567890!"  # noqa: S105  # nosec B105

# Shortest SECRET_KEY accepted outside debug mode. The key signs sessions, CSRF
# tokens, password-reset links and (by default) JWTs.
MIN_SECRET_KEY_LENGTH = 32

# Fragments that only appear in documentation examples and scaffolding defaults.
_PLACEHOLDER_MARKERS = (
    "django-insecure",
    "change-me",
    "changeme",
    "change-this",
    "change-in-production",
    "must-be-replaced",
    "replace-me",
    "your-secret-key",
    "dummy",
    "example",
)

DEV_SECRET_KEY_FILENAME = ".dev-secret-key"  # noqa: S105  # nosec B105 - a file name

_TRUE_VALUES = frozenset({"1", "true", "yes", "on", "t", "y"})
_FALSE_VALUES = frozenset({"0", "false", "no", "off", "f", "n", ""})


def _parse_bool(val: Any) -> bool:
    if isinstance(val, bool):
        return val
    if isinstance(val, int | float):
        return bool(val)
    if isinstance(val, str):
        return val.strip().lower() in _TRUE_VALUES
    return False


def _parse_bool_strict(name: str, val: Any) -> bool:
    """Parse a boolean, rejecting values that are neither clearly true nor false."""
    if isinstance(val, str):
        lowered = val.strip().lower()
        if lowered in _TRUE_VALUES:
            return True
        if lowered in _FALSE_VALUES:
            return False
        raise ValueError(
            f"{name}={val!r} is not a valid boolean (use 1/0, true/false, yes/no or on/off)"
        )
    return _parse_bool(val)


def _parse_csv_list(val: Any) -> list[str]:
    if isinstance(val, list):
        return [str(x).strip() for x in val if str(x).strip()]
    if isinstance(val, str):
        return [item.strip() for item in val.split(",") if item.strip()]
    return []


def _unwrap_optional(target_type: Any) -> Any:
    """``int | None`` -> ``int`` so optional fields coerce like their base type."""
    args = [arg for arg in typing.get_args(target_type) if arg is not type(None)]
    if typing.get_origin(target_type) in (typing.Union, type(int | None)) and len(args) == 1:
        return args[0]
    return target_type


def _coerce_field_val(name: str, val: Any, target_type: Any) -> Any:
    """Coerce a raw environment string to the declared field type."""
    if val is None:
        return None

    optional = target_type is not _unwrap_optional(target_type)
    target_type = _unwrap_optional(target_type)
    origin = typing.get_origin(target_type) or target_type

    if optional and isinstance(val, str) and not val.strip() and origin is not str:
        return None
    if origin is bool:
        return _parse_bool_strict(name, val)
    if origin is list:
        return _parse_csv_list(val)
    if origin is int:
        try:
            return int(str(val).strip())
        except ValueError:
            raise ValueError(f"{name}={val!r} is not a valid integer") from None
    if origin is float:
        try:
            return float(str(val).strip())
        except ValueError:
            raise ValueError(f"{name}={val!r} is not a valid number") from None
    if origin is str:
        return str(val)
    return val


def parse_dotenv(text: str) -> dict[str, str]:
    """Parse ``.env`` file content.

    Supports ``KEY=value``, an optional ``export`` prefix, single- or
    double-quoted values, blank lines and ``#`` comments (full-line, or trailing
    after whitespace on unquoted values). There is no variable interpolation and
    nothing is ever executed.
    """
    values: dict[str, str] = {}
    for raw_line in text.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        if key.startswith("export "):
            key = key[len("export ") :].strip()
        if not key or not key.replace("_", "").isalnum():
            continue
        value = value.strip()
        closing = value.find(value[0], 1) if value[:1] in ('"', "'") else -1
        trailing = value[closing + 1 :].strip() if closing > 0 else None
        if trailing is not None and (not trailing or trailing.startswith("#")):
            # Quoted value, optionally followed by a comment: KEY="a b"  # note
            value = value[1:closing]
        else:
            for marker in (" #", "\t#"):
                if marker in value:
                    value = value.split(marker, 1)[0].rstrip()
        values[key] = value
    return values


def is_weak_secret_key(secret_key: str) -> str | None:
    """Return why ``secret_key`` is unfit for production, or ``None`` if it is fine."""
    if not secret_key:
        return "it is empty"
    lowered = secret_key.lower()
    if secret_key == INSECURE_SECRET_KEY or any(
        marker in lowered for marker in _PLACEHOLDER_MARKERS
    ):
        return "it is a documentation or scaffolding placeholder"
    if len(secret_key) < MIN_SECRET_KEY_LENGTH:
        return f"it is shorter than {MIN_SECRET_KEY_LENGTH} characters"
    if len(set(secret_key)) < 8:
        return "it has too few distinct characters"
    return None


def _load_or_create_dev_secret_key(base_dir: Path | None) -> str:
    """Return a stable per-checkout development key.

    Persisting it (git-ignored, owner-readable only) keeps sessions and tokens
    valid across auto-reloads and across the processes of a multi-process dev
    server, which a key generated per process would not.
    """
    generated = f"django-insecure-dev-only-{secrets.token_urlsafe(50)}"
    if base_dir is None:
        return generated
    key_file = Path(base_dir) / DEV_SECRET_KEY_FILENAME
    try:
        existing = key_file.read_text(encoding="utf-8").strip()
        if existing:
            return existing
    except OSError:
        pass
    try:
        # O_EXCL: if another process created the file first, read theirs instead.
        fd = os.open(key_file, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    except FileExistsError:
        with contextlib.suppress(OSError):
            existing = key_file.read_text(encoding="utf-8").strip()
            if existing:
                return existing
        return generated
    except OSError:
        return generated  # read-only checkout: fall back to a per-process key
    with os.fdopen(fd, "w", encoding="utf-8") as handle:
        handle.write(generated + "\n")
    return generated


class BaseEnvSettings(msgspec.Struct, kw_only=True):
    """Base class for typed, validated environment settings."""

    @classmethod
    def load_from_env[T: BaseEnvSettings](
        cls: type[T],
        env_dict: dict[str, str] | None = None,
        dotenv_path: str | Path | None = None,
        base_dir: Path | None = None,
    ) -> T:
        """Load, coerce and validate settings from the environment.

        Args:
            env_dict: Source mapping (defaults to ``os.environ``).
            dotenv_path: Optional ``.env`` file; defaults to ``base_dir / ".env"``.
            base_dir: Project root, used for the default ``.env`` location, the
                default SQLite path and the persisted development secret key.

        Raises:
            RuntimeError: A value is malformed or a production safety rule is violated.
        """
        source = dict(os.environ) if env_dict is None else dict(env_dict)

        if dotenv_path is None and base_dir is not None:
            dotenv_path = base_dir / ".env"
        if dotenv_path and Path(dotenv_path).is_file():
            try:
                file_values = parse_dotenv(Path(dotenv_path).read_text(encoding="utf-8"))
            except (OSError, UnicodeDecodeError) as exc:
                raise RuntimeError(f"Could not read {dotenv_path}: {exc}") from exc
            for key, value in file_values.items():
                source.setdefault(key, value)

        field_names = {f.name for f in msgspec.structs.fields(cls)}
        data: dict[str, Any] = {}
        try:
            for field in msgspec.structs.fields(cls):
                if field.name in source:
                    data[field.name] = _coerce_field_val(field.name, source[field.name], field.type)
        except ValueError as exc:
            raise RuntimeError(f"Invalid environment configuration: {exc}") from None

        # DEBUG is fail-safe: off unless explicitly enabled.
        debug = bool(data.get("DEBUG", False)) if "DEBUG" in field_names else False
        if "DEBUG" in field_names:
            data["DEBUG"] = debug

        if "DATABASE_URL" in field_names and not data.get("DATABASE_URL") and base_dir:
            if not debug:
                raise RuntimeError(
                    "DATABASE_URL must be set when DEBUG is off. The SQLite fallback is for "
                    "local development only."
                )
            data["DATABASE_URL"] = f"sqlite:///{base_dir / 'db.sqlite3'}"

        if "SECRET_KEY" in field_names:
            secret_key = str(data.get("SECRET_KEY") or "").strip()
            if debug:
                if not secret_key or secret_key == INSECURE_SECRET_KEY:
                    secret_key = _load_or_create_dev_secret_key(base_dir)
            else:
                weakness = is_weak_secret_key(secret_key)
                if weakness:
                    raise RuntimeError(
                        f"SECRET_KEY is not usable with DEBUG off: {weakness}. Set SECRET_KEY "
                        "to a long random value, for example the output of "
                        '`python -c "import secrets; print(secrets.token_urlsafe(64))"`. '
                        "For local development, copy .env.example to .env (it sets DEBUG=1)."
                    )
            data["SECRET_KEY"] = secret_key

        # Any additional signing key is held to the same standard as SECRET_KEY: a
        # guessable token-signing key lets anyone mint credentials.
        if not debug:
            for name in sorted(field_names):
                if name == "SECRET_KEY" or not name.endswith(("_SIGNING_KEY", "_SECRET_KEY")):
                    continue
                value = str(data.get(name) or "").strip()
                weakness = is_weak_secret_key(value) if value else None
                if weakness:
                    raise RuntimeError(f"{name} is not usable with DEBUG off: {weakness}.")

        # Developer tooling is opt-in, and never available outside debug mode
        # whatever the environment says.
        if "ENABLE_MCP_SERVER" in field_names:
            data["ENABLE_MCP_SERVER"] = debug and bool(data.get("ENABLE_MCP_SERVER", False))

        if "USE_REDIS_CACHE" in field_names:
            # A cache needs somewhere to connect: an explicitly empty REDIS_URL
            # switches it off rather than failing on the first cache call.
            declared = {f.name: f.default for f in msgspec.structs.fields(cls)}
            default_url = declared.get("REDIS_URL", "")
            redis_url = data.get(
                "REDIS_URL", "" if default_url is msgspec.NODEFAULT else default_url
            )
            data["USE_REDIS_CACHE"] = bool(data.get("USE_REDIS_CACHE")) and bool(
                str(redis_url or "").strip()
            )

        if "ALLOWED_HOSTS" in field_names:
            hosts = data.get("ALLOWED_HOSTS") or []
            if not debug and "*" in hosts:
                raise RuntimeError(
                    "ALLOWED_HOSTS must not contain '*' when DEBUG is off; list the hostnames "
                    "this service answers to (a leading dot matches subdomains)."
                )
            # Never default to a wildcard: loopback in development, nothing in
            # production (Django then rejects every host until one is configured).
            data["ALLOWED_HOSTS"] = hosts or (["localhost", "127.0.0.1", "[::1]"] if debug else [])

        try:
            return msgspec.convert(data, cls)
        except msgspec.ValidationError as exc:
            raise RuntimeError(f"Invalid environment configuration: {exc}") from None

import os
import secrets
import stat
from pathlib import Path

import msgspec
import pytest

from app.config import EnvSettings
from django_lightning.env import (
    DEV_SECRET_KEY_FILENAME,
    INSECURE_SECRET_KEY,
    BaseEnvSettings,
    _parse_bool,
    _parse_csv_list,
    is_weak_secret_key,
    parse_dotenv,
)

# Generated per run: a literal here would be indistinguishable from a real key to
# secret scanners, and no test depends on a particular value.
STRONG_KEY = secrets.token_urlsafe(48)
PROD = {"DEBUG": "0", "SECRET_KEY": STRONG_KEY, "DATABASE_URL": "postgres://u:p@db:5432/app"}


def test_parse_bool_utility():
    assert _parse_bool(True) is True
    assert _parse_bool(False) is False
    assert _parse_bool("1") is True
    assert _parse_bool("true") is True
    assert _parse_bool("YES") is True
    assert _parse_bool("0") is False
    assert _parse_bool("false") is False
    assert _parse_bool("no") is False


def test_parse_csv_list_utility():
    assert _parse_csv_list("a, b, c") == ["a", "b", "c"]
    assert _parse_csv_list(["x", "y"]) == ["x", "y"]
    assert _parse_csv_list("") == []


def test_debug_is_off_unless_explicitly_enabled():
    # An empty environment is treated as production and refuses to boot insecurely.
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        EnvSettings.load_from_env(env_dict={})


def test_no_test_runner_backdoor_enables_debug():
    # Merely running under a test runner must not switch debug mode on.
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        EnvSettings.load_from_env(env_dict={"PYTEST_VERSION": "9.0.0", "PYTEST_CURRENT_TEST": "x"})


def test_development_defaults():
    settings = EnvSettings.load_from_env(env_dict={"DEBUG": "1"})
    assert settings.DEBUG is True
    # Developer tooling is opt-in even in development.
    assert settings.ENABLE_MCP_SERVER is False
    opted_in = EnvSettings.load_from_env(env_dict={"DEBUG": "1", "ENABLE_MCP_SERVER": "1"})
    assert opted_in.ENABLE_MCP_SERVER is True
    # ALLOWED_HOSTS must never silently become a wildcard.
    assert settings.ALLOWED_HOSTS == ["localhost", "127.0.0.1", "[::1]"]
    assert settings.SECRET_KEY
    assert settings.SECRET_KEY != INSECURE_SECRET_KEY


def test_dev_secret_key_is_persisted_and_private(tmp_path: Path):
    first = EnvSettings.load_from_env(env_dict={"DEBUG": "1"}, base_dir=tmp_path)
    second = EnvSettings.load_from_env(env_dict={"DEBUG": "1"}, base_dir=tmp_path)
    # Stable across processes and reloads, so dev tokens and sessions keep working.
    assert first.SECRET_KEY == second.SECRET_KEY

    key_file = tmp_path / DEV_SECRET_KEY_FILENAME
    assert key_file.read_text(encoding="utf-8").strip() == first.SECRET_KEY
    if os.name == "posix":
        assert stat.S_IMODE(key_file.stat().st_mode) == 0o600


def test_dev_secret_key_file_is_never_used_in_production(tmp_path: Path):
    (tmp_path / DEV_SECRET_KEY_FILENAME).write_text(STRONG_KEY, encoding="utf-8")
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        EnvSettings.load_from_env(
            env_dict={"DEBUG": "0", "DATABASE_URL": PROD["DATABASE_URL"]}, base_dir=tmp_path
        )


@pytest.mark.parametrize(
    "weak_key",
    [
        "",
        INSECURE_SECRET_KEY,
        "short-key",
        "prod-secret-key-must-be-replaced-in-vault-or-k8s-secrets",
        "dev-secret-key-change-in-production-1234567890",
        "build-dummy-key-1234567890-abcdefghijklmnop",
        "a" * 64,
    ],
)
def test_production_rejects_weak_or_placeholder_secret_keys(weak_key):
    assert is_weak_secret_key(weak_key)
    with pytest.raises(RuntimeError, match="SECRET_KEY"):
        EnvSettings.load_from_env(env_dict={**PROD, "SECRET_KEY": weak_key})


def test_production_accepts_a_strong_key_and_stays_locked_down():
    assert is_weak_secret_key(STRONG_KEY) is None
    settings = EnvSettings.load_from_env(env_dict=PROD)
    assert settings.DEBUG is False
    assert settings.ALLOWED_HOSTS == []
    assert settings.ENABLE_MCP_SERVER is False


def test_production_requires_a_database_url(tmp_path: Path):
    env = {"DEBUG": "0", "SECRET_KEY": STRONG_KEY}
    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        EnvSettings.load_from_env(env_dict=env, base_dir=tmp_path)
    # In development the SQLite fallback is fine.
    dev = EnvSettings.load_from_env(env_dict={"DEBUG": "1"}, base_dir=tmp_path)
    assert f"sqlite:///{tmp_path / 'db.sqlite3'}" == dev.DATABASE_URL


def test_production_rejects_wildcard_allowed_hosts():
    with pytest.raises(RuntimeError, match="ALLOWED_HOSTS"):
        EnvSettings.load_from_env(env_dict={**PROD, "ALLOWED_HOSTS": "*"})
    # Wildcards remain available for local development.
    dev = EnvSettings.load_from_env(env_dict={"DEBUG": "1", "ALLOWED_HOSTS": "*"})
    assert dev.ALLOWED_HOSTS == ["*"]


def test_mcp_server_cannot_be_enabled_in_production():
    settings = EnvSettings.load_from_env(env_dict={**PROD, "ENABLE_MCP_SERVER": "1"})
    assert settings.ENABLE_MCP_SERVER is False
    dev_off = EnvSettings.load_from_env(env_dict={"DEBUG": "1", "ENABLE_MCP_SERVER": "0"})
    assert dev_off.ENABLE_MCP_SERVER is False


@pytest.mark.parametrize("weak", ["secret", "changeme-changeme-changeme-changeme", "a" * 40])
def test_production_rejects_a_weak_jwt_signing_key(weak):
    # A guessable token-signing key lets anyone mint staff credentials.
    with pytest.raises(RuntimeError, match="JWT_SIGNING_KEY"):
        EnvSettings.load_from_env(env_dict={**PROD, "JWT_SIGNING_KEY": weak})
    # Unset is fine (a key is derived from SECRET_KEY), as is a strong value.
    assert EnvSettings.load_from_env(env_dict=PROD).JWT_SIGNING_KEY == ""
    other_key = STRONG_KEY[::-1]
    strong = EnvSettings.load_from_env(env_dict={**PROD, "JWT_SIGNING_KEY": other_key})
    assert other_key == strong.JWT_SIGNING_KEY
    # Development is not held to it.
    EnvSettings.load_from_env(env_dict={"DEBUG": "1", "JWT_SIGNING_KEY": weak})


def test_env_settings_custom_values():
    settings = EnvSettings.load_from_env(
        env_dict={
            **PROD,
            "ALLOWED_HOSTS": "api.example.com, admin.example.com",
            "DB_POOL_MAX_SIZE": "24",
            "CORS_ALLOWED_ORIGINS": "https://app.example.com",
            "USE_REDIS_CACHE": "true",
            "SECURE_HSTS_SECONDS": "31536000",
        }
    )
    assert settings.SECRET_KEY == STRONG_KEY
    assert settings.ALLOWED_HOSTS == ["api.example.com", "admin.example.com"]
    assert settings.DB_POOL_MAX_SIZE == 24
    assert settings.CORS_ALLOWED_ORIGINS == ["https://app.example.com"]
    assert settings.USE_REDIS_CACHE is True
    assert settings.SECURE_HSTS_SECONDS == 31_536_000


def test_redis_cache_disabled_when_url_empty():
    settings = EnvSettings.load_from_env(
        env_dict={"DEBUG": "1", "USE_REDIS_CACHE": "true", "REDIS_URL": ""}
    )
    assert settings.USE_REDIS_CACHE is False


@pytest.mark.parametrize(
    ("name", "value"),
    [("DB_POOL_MAX_SIZE", "lots"), ("DEBUG", "maybe"), ("SECURE_HSTS_SECONDS", "1h")],
)
def test_malformed_values_fail_at_startup_with_the_variable_name(name, value):
    with pytest.raises(RuntimeError, match=name):
        EnvSettings.load_from_env(env_dict={"DEBUG": "1", name: value})


def test_dotenv_parsing_rules():
    parsed = parse_dotenv(
        "\n".join(
            [
                "# full-line comment",
                "PLAIN=value",
                "export EXPORTED=yes",
                'DOUBLE="quoted # not a comment"',
                "SINGLE='it stays'",
                "TRAILING=abc   # trailing comment",
                "URL=postgres://u:p@h/db?sslmode=require#frag",
                "EMPTY=",
                'QUOTED_THEN_COMMENT="abc def" # prod key',
                "SINGLE_THEN_COMMENT='0'  # off",
                'HASH_INSIDE="a#b"',
                "not a pair",
                "bad key=1",
            ]
        )
    )
    assert parsed == {
        "QUOTED_THEN_COMMENT": "abc def",
        "SINGLE_THEN_COMMENT": "0",
        "HASH_INSIDE": "a#b",
        "PLAIN": "value",
        "EXPORTED": "yes",
        "DOUBLE": "quoted # not a comment",
        "SINGLE": "it stays",
        "TRAILING": "abc",
        "URL": "postgres://u:p@h/db?sslmode=require#frag",
        "EMPTY": "",
    }


def test_dotenv_file_is_loaded_and_environment_wins(tmp_path: Path):
    dotenv = tmp_path / ".env"
    dotenv.write_text(
        f"SECRET_KEY={STRONG_KEY}\nDEBUG=0\nDB_POOL_MAX_SIZE=3\n"
        "DATABASE_URL=postgres://u:p@db:5432/app\n",
        encoding="utf-8",
    )
    from_file = EnvSettings.load_from_env(env_dict={}, dotenv_path=dotenv)
    assert from_file.SECRET_KEY == STRONG_KEY
    assert from_file.DEBUG is False
    assert from_file.DB_POOL_MAX_SIZE == 3

    overridden = EnvSettings.load_from_env(env_dict={"DB_POOL_MAX_SIZE": "9"}, dotenv_path=dotenv)
    assert overridden.DB_POOL_MAX_SIZE == 9


def test_env_settings_is_a_msgspec_struct():
    settings = EnvSettings.load_from_env(env_dict={"DEBUG": "1"})
    fields = msgspec.structs.asdict(settings)
    assert "SECRET_KEY" in fields
    assert "DEBUG" in fields


def test_env_settings_declarative_expansion():
    class ExpandedSettings(EnvSettings, kw_only=True):
        SENTRY_DSN: str = ""
        MAX_WORKERS: int = 4
        FEATURE_V2_ENABLED: bool = False
        SAMPLE_RATE: float | None = None

    settings = ExpandedSettings.load_from_env(
        env_dict={
            "DEBUG": "1",
            "SENTRY_DSN": "https://sentry.example.com/1",
            "MAX_WORKERS": "8",
            "FEATURE_V2_ENABLED": "true",
            "SAMPLE_RATE": "0.25",
        }
    )
    assert settings.SENTRY_DSN == "https://sentry.example.com/1"
    assert settings.MAX_WORKERS == 8
    assert settings.FEATURE_V2_ENABLED is True
    assert settings.SAMPLE_RATE == 0.25

    unset = ExpandedSettings.load_from_env(env_dict={"DEBUG": "1", "SAMPLE_RATE": ""})
    assert unset.SAMPLE_RATE is None


def test_base_env_settings_works_without_the_starter_fields():
    class CustomProjectSettings(BaseEnvSettings, kw_only=True):
        PROJECT_NAME: str = "My Project"
        WORKER_CONCURRENCY: int = 5

    settings = CustomProjectSettings.load_from_env(
        env_dict={"PROJECT_NAME": "Lightning API", "WORKER_CONCURRENCY": "16"}
    )
    assert settings.PROJECT_NAME == "Lightning API"
    assert settings.WORKER_CONCURRENCY == 16

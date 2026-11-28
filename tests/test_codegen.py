"""`manage.py generate_rust_models`: typed Rust structs for custom Rust code."""

import pytest
from django.core.management import call_command
from django.core.management.base import CommandError

from django_lightning.management.commands.generate_rust_models import (
    rust_field_name,
    rust_type_for,
)
from tests.sampleapp.models import Product, Ticket, Vault


def _generate(tmp_path, *labels):
    output = tmp_path / "models.rs"
    call_command("generate_rust_models", output=str(output), apps=list(labels) or None)
    return output.read_text(encoding="utf-8")


def test_generates_structs_with_metadata(tmp_path):
    code = _generate(tmp_path, "app")
    assert "pub struct UserRow {" in code
    assert "pub struct TenantMemberRow {" in code
    assert 'pub const TABLE_NAME: &\'static str = "app_user";' in code
    assert 'pub const PK: &\'static str = "id";' in code
    assert "use sqlx::FromRow;" in code


def test_credential_columns_are_never_mirrored(tmp_path):
    code = _generate(tmp_path, "app", "sampleapp")
    assert "pub password:" not in code
    assert "pub key_hash:" not in code
    assert "pub api_token:" not in code
    assert "/// Not mirrored: password (sensitive)." in code


def test_types_are_exact_and_nullable_columns_are_options(tmp_path):
    code = _generate(tmp_path, "sampleapp")
    # Money stays an exact decimal; UUIDs and JSON keep their native types.
    assert "pub price: sqlx::types::Decimal," in code
    assert "pub public_id: sqlx::types::Uuid," in code
    assert "pub attributes: sqlx::types::JsonValue," in code
    assert "pub weight: Option<f64>," in code
    assert "pub views: i64," in code
    assert "pub quantity: i32," in code
    assert "pub released_on: Option<sqlx::types::time::Date>," in code
    assert "pub available_from: Option<sqlx::types::time::Time>," in code
    # Timestamps serialize as RFC 3339 text, with the Option-aware helper when nullable.
    assert '#[serde(with = "time::serde::rfc3339")]\n    pub created_at:' in code
    assert "pub thumbnail: Option<Vec<u8>>," in code
    assert "pub category_id: Option<i64>," in code
    # A UUID primary key is typed as a UUID, not assumed to be an integer.
    assert "pub id: sqlx::types::Uuid," in code


def test_rust_keywords_become_raw_identifiers(tmp_path):
    assert "pub r#type: String," in _generate(tmp_path, "sampleapp")
    assert rust_field_name("type") == ("r#type", None)
    assert rust_field_name("match") == ("r#match", None)
    assert rust_field_name("self") == ("self_", "self")
    assert rust_field_name("order-total") == ("order_total", "order-total")
    assert rust_field_name("2fa") == ("col_2fa", "2fa")
    assert rust_field_name("email") == ("email", None)


def test_field_type_resolution():
    assert rust_type_for(Product._meta.get_field("category")) == "i64"
    assert rust_type_for(Ticket._meta.get_field("id")) == "sqlx::types::Uuid"
    assert rust_type_for(Vault._meta.get_field("payload")) == "String"


def test_all_project_apps_are_discovered_by_default(tmp_path):
    code = _generate(tmp_path)
    assert "pub struct UserRow {" in code
    assert "pub struct ProductRow {" in code
    # Third-party and framework tables are not the project's to mirror.
    assert "django_session" not in code
    assert "django_lightning_asyncmigration" not in code


@pytest.mark.parametrize(
    ("path", "expected"),
    [
        ("/srv/project/billing", True),
        ("/opt/overlay/lib/python3.13/site-packages/django/contrib/sessions", False),
        ("/usr/lib/python3/dist-packages/somepkg", False),
    ],
)
def test_installed_packages_are_not_project_apps(path, expected):
    from types import SimpleNamespace

    from django_lightning.management.commands.generate_rust_models import _is_project_app

    assert _is_project_app(SimpleNamespace(path=path)) is expected


def test_check_mode_detects_drift(tmp_path):
    output = tmp_path / "models.rs"
    with pytest.raises(CommandError, match="out of date"):
        call_command("generate_rust_models", output=str(output), apps=["app"], check=True)

    call_command("generate_rust_models", output=str(output), apps=["app"])
    call_command("generate_rust_models", output=str(output), apps=["app"], check=True)

    output.write_text(
        output.read_text(encoding="utf-8") + "\n// edited by hand\n", encoding="utf-8"
    )
    with pytest.raises(CommandError, match="out of date"):
        call_command("generate_rust_models", output=str(output), apps=["app"], check=True)


def test_unknown_app_is_a_clear_error(tmp_path):
    with pytest.raises(CommandError):
        _generate(tmp_path, "no_such_app")


def test_committed_models_match_the_django_schema():
    """The checked-in Rust structs must not drift from the starter's models."""
    from pathlib import Path

    from django_lightning.management.commands.generate_rust_models import DEFAULT_OUTPUT

    if not Path(DEFAULT_OUTPUT).exists():
        pytest.skip("project has no Rust workspace")
    call_command("generate_rust_models", apps=["app"], check=True)

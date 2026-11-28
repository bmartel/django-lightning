"""Generate typed Rust row structs from Django models.

The native query engine does not need generated code: it serves any queryset
dynamically. This command is for writing your *own* Rust against your schema
(custom queries, batch jobs, CPU-heavy transforms): it mirrors each model as a
``#[derive(sqlx::FromRow, Serialize)]`` struct in the ``app_models`` crate so the
compiler checks your Rust code against the Django schema.

Usage:
    python manage.py generate_rust_models               # all project apps
    python manage.py generate_rust_models --app billing --app orders
    python manage.py generate_rust_models --check       # CI: fail if out of date
"""

from __future__ import annotations

import sysconfig
from pathlib import Path
from typing import Any

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import models

from django_lightning.native import is_sensitive_field

DEFAULT_OUTPUT = "rust_core/crates/app_models/src/models.rs"

# Most specific first: DateTimeField subclasses DateField, the auto and positive
# integer fields subclass their plain counterparts.
FIELD_TYPE_MAP: tuple[tuple[type[models.Field], str], ...] = (
    (models.BooleanField, "bool"),
    (models.SmallAutoField, "i16"),
    (models.BigAutoField, "i64"),
    (models.AutoField, "i32"),
    # PostgreSQL has no unsigned integers; Django stores "positive" fields as
    # signed columns with a CHECK constraint.
    (models.PositiveSmallIntegerField, "i16"),
    (models.PositiveBigIntegerField, "i64"),
    (models.PositiveIntegerField, "i32"),
    (models.SmallIntegerField, "i16"),
    (models.BigIntegerField, "i64"),
    (models.IntegerField, "i32"),
    (models.FloatField, "f64"),
    # Exact decimal type: never route money through a float.
    (models.DecimalField, "sqlx::types::Decimal"),
    (models.DateTimeField, "sqlx::types::time::OffsetDateTime"),
    (models.DateField, "sqlx::types::time::Date"),
    (models.TimeField, "sqlx::types::time::Time"),
    (models.UUIDField, "sqlx::types::Uuid"),
    (models.JSONField, "sqlx::types::JsonValue"),
    (models.BinaryField, "Vec<u8>"),
    (models.CharField, "String"),
    (models.TextField, "String"),
    (models.FileField, "String"),
    (models.FilePathField, "String"),
)

DATETIME_TYPE = "sqlx::types::time::OffsetDateTime"

# Strict and reserved Rust keywords cannot be field names; they are emitted as raw
# identifiers (`r#type`). `self`, `Self`, `super` and `crate` cannot even be raw,
# so those get a trailing underscore plus an explicit column rename.
RUST_KEYWORDS = frozenset(
    [
        "as",
        "async",
        "await",
        "break",
        "const",
        "continue",
        "dyn",
        "else",
        "enum",
        "extern",
        "false",
        "fn",
        "for",
        "gen",
        "if",
        "impl",
        "in",
        "let",
        "loop",
        "match",
        "mod",
        "move",
        "mut",
        "pub",
        "ref",
        "return",
        "static",
        "struct",
        "trait",
        "true",
        "try",
        "type",
        "unsafe",
        "use",
        "where",
        "while",
        "abstract",
        "become",
        "box",
        "do",
        "final",
        "macro",
        "override",
        "priv",
        "typeof",
        "unsized",
        "virtual",
        "yield",
        "union",
    ]
)
RUST_UNRAWABLE = frozenset({"self", "Self", "super", "crate"})


def rust_field_name(column: str) -> tuple[str, str | None]:
    """Return ``(identifier, rename)`` for a database column name."""
    ident = column
    if not ident.isidentifier() or not ident.isascii():
        ident = "".join(ch if ch.isascii() and (ch.isalnum() or ch == "_") else "_" for ch in ident)
        if not ident or ident[0].isdigit():
            ident = f"col_{ident}"
        return ident, column
    if ident in RUST_UNRAWABLE:
        return f"{ident}_", column
    if ident in RUST_KEYWORDS:
        return f"r#{ident}", None
    return ident, None


def rust_type_for(field: models.Field) -> str | None:
    """Rust type for a concrete model field, or ``None`` if there is no safe mapping."""
    target: Any = field
    for _ in range(8):  # follow relations to the column type they store
        nxt = getattr(target, "target_field", None) if target.remote_field is not None else None
        if nxt is None or nxt is target:
            break
        target = nxt
    for klass, rust_type in FIELD_TYPE_MAP:
        if isinstance(target, klass):
            return rust_type
    return None


_INSTALLED_PACKAGE_DIRS = frozenset({"site-packages", "dist-packages"})


def _is_project_app(app_config) -> bool:
    """Apps living outside installed-package directories are the project's own."""
    app_path = Path(app_config.path).resolve()
    # Covers environments whose packages are not under this interpreter's own
    # paths: overlay environments, user installs, Debian's dist-packages.
    if _INSTALLED_PACKAGE_DIRS.intersection(app_path.parts):
        return False
    site_packages = [
        Path(p).resolve() for p in {sysconfig.get_path("purelib"), sysconfig.get_path("platlib")}
    ]
    return not any(sp == app_path or sp in app_path.parents for sp in site_packages)


class Command(BaseCommand):
    help = "Generate typed Rust row structs (sqlx::FromRow) from Django models."

    def add_arguments(self, parser):
        parser.add_argument(
            "--output",
            default=DEFAULT_OUTPUT,
            help=f"Rust file to write (default: {DEFAULT_OUTPUT}).",
        )
        parser.add_argument(
            "--app",
            action="append",
            dest="apps",
            default=None,
            metavar="APP_LABEL",
            help="App label to include; repeatable. Default: every app in the project tree.",
        )
        parser.add_argument(
            "--check",
            action="store_true",
            help="Do not write; exit with an error if the file is missing or out of date.",
        )

    def handle(self, *args: Any, **options: Any) -> None:
        output_path = Path(options["output"])
        if options["apps"]:
            try:
                app_configs = [apps.get_app_config(label) for label in options["apps"]]
            except LookupError as exc:
                raise CommandError(str(exc)) from exc
        else:
            app_configs = [
                config
                for config in apps.get_app_configs()
                if _is_project_app(config) and config.name != "django_lightning"
            ]

        model_list = sorted(
            (model for config in app_configs for model in config.get_models()),
            key=lambda m: (m._meta.app_label, m.__name__),
        )
        content = self.render(model_list)

        if options["check"]:
            current = output_path.read_text(encoding="utf-8") if output_path.exists() else None
            if current != content:
                raise CommandError(
                    f"{output_path} is out of date. Run `manage.py generate_rust_models`."
                )
            self.stdout.write(self.style.SUCCESS(f"{output_path} is up to date."))
            return

        output_path.parent.mkdir(parents=True, exist_ok=True)
        output_path.write_text(content, encoding="utf-8")
        self.stdout.write(
            self.style.SUCCESS(f"Generated {len(model_list)} Rust structs in {output_path}.")
        )

    def render(self, model_list: list[type[models.Model]]) -> str:
        # Two apps may define a model with the same class name; qualify those.
        counts: dict[str, int] = {}
        for model in model_list:
            counts[model.__name__] = counts.get(model.__name__, 0) + 1

        blocks = [
            "// Generated by `manage.py generate_rust_models`. Do not edit by hand:\n"
            "// the Django models are the source of truth. Re-run after schema changes.\n"
            "//\n"
            "// Columns whose names look like credentials (password, token, secret, ...)\n"
            "// are intentionally not mirrored, so generic Rust code cannot leak them.\n"
            "\n"
            "use serde::{Deserialize, Serialize};\n"
            "use sqlx::FromRow;\n"
        ]
        for model in model_list:
            name = model.__name__
            if counts[name] > 1:
                prefix = "".join(part.capitalize() for part in model._meta.app_label.split("_"))
                name = f"{prefix}{name}"
            blocks.append(self._render_model(model, f"{name}Row"))
        return "\n".join(blocks)

    def _render_model(self, model: type[models.Model], struct_name: str) -> str:
        opts = model._meta
        fields: list[str] = []
        columns: list[str] = []
        skipped: list[str] = []

        for field in opts.concrete_fields:
            column = field.column or field.attname
            if is_sensitive_field(column):
                skipped.append(f"{column} (sensitive)")
                continue
            rust_type = rust_type_for(field)
            if rust_type is None:
                skipped.append(f"{column} ({type(field).__name__} has no Rust mapping)")
                self.stderr.write(
                    self.style.WARNING(
                        f"{opts.label}.{field.name}: {type(field).__name__} is not mapped; "
                        "column skipped."
                    )
                )
                continue
            if rust_type == DATETIME_TYPE:
                # Serialize instants as RFC 3339 text, the format the HTTP API uses,
                # instead of serde's default tuple representation.
                helper = "time::serde::rfc3339::option" if field.null else "time::serde::rfc3339"
                fields.append(f'    #[serde(with = "{helper}")]')
            if field.null:
                rust_type = f"Option<{rust_type}>"
            ident, rename = rust_field_name(column)
            if rename is not None:
                escaped = rename.replace("\\", "\\\\").replace('"', '\\"')
                fields.append(f'    #[sqlx(rename = "{escaped}")]')
                fields.append(f'    #[serde(rename = "{escaped}")]')
            fields.append(f"    pub {ident}: {rust_type},")
            columns.append(column)

        lines = [
            f"/// Row of Django model `{opts.label}` (table `{opts.db_table}`).",
        ]
        lines += [f"/// Not mirrored: {entry}." for entry in skipped]
        lines += [
            "#[derive(Debug, Clone, Serialize, Deserialize, FromRow)]",
            f"pub struct {struct_name} {{",
            *fields,
            "}",
            "",
            f"impl {struct_name} {{",
            f'    pub const TABLE_NAME: &\'static str = "{opts.db_table}";',
            f'    pub const PK: &\'static str = "{opts.pk.column}";',
            "    /// Columns in struct order. Quote them when building SQL.",
            "    pub const COLUMNS: &'static [&'static str] = &[",
            *[f'        "{column}",' for column in columns],
            "    ];",
            "}",
            "",
        ]
        return "\n".join(lines)

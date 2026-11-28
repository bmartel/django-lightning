"""Generate a typed async API for an existing Django model.

Usage:
    python manage.py generate_resource billing.Invoice
    python manage.py generate_resource billing.Invoice --dry-run
    python manage.py generate_resource billing.Invoice --force

From the model's fields this writes, inside the model's app:

- ``schemas/<model>.py``: msgspec structs for create, partial update and output,
  with length limits taken from the model;
- ``routes/<model>.py``: list (keyset-paginated), retrieve, create, partial
  update and delete handlers. Reads are served by the native engine;
- ``tests/test_<model>_api.py``: checks that every route rejects anonymous calls.

Generated handlers require an authenticated caller. That is a starting point, not
an authorization model: add ownership or tenant scoping before exposing data that
belongs to individual users. The files are yours to edit; nothing regenerates them.
"""

from __future__ import annotations

import re
import shutil
import subprocess  # nosec B404 - runs the project's own formatter with a fixed argv
from pathlib import Path
from typing import Any

from django.apps import apps
from django.core.management.base import BaseCommand, CommandError
from django.db import models
from django.utils.text import slugify

from django_lightning.native import is_sensitive_field

# (field class, Python annotation, import line or None). Most specific first.
_PY_TYPES: tuple[tuple[type[models.Field], str, str | None], ...] = (
    (models.BooleanField, "bool", None),
    (models.IntegerField, "int", None),
    (models.FloatField, "float", None),
    (models.DecimalField, "Decimal", "from decimal import Decimal"),
    (models.DateTimeField, "dt.datetime", "import datetime as dt"),
    (models.DateField, "dt.date", "import datetime as dt"),
    (models.TimeField, "dt.time", "import datetime as dt"),
    (models.UUIDField, "uuid.UUID", "import uuid"),
    (models.JSONField, "Any", "from typing import Any"),
    (models.CharField, "str", None),
    (models.TextField, "str", None),
    (models.FileField, "str", None),
    (models.FilePathField, "str", None),
    (models.GenericIPAddressField, "str", None),
)


def camel_to_snake(name: str) -> str:
    partial = re.sub(r"(.)([A-Z][a-z]+)", r"\1_\2", name)
    return re.sub(r"([a-z0-9])([A-Z])", r"\1_\2", partial).lower()


def _storage_field(field: models.Field) -> models.Field:
    """The field whose column type a relation actually stores."""
    target: Any = field
    for _ in range(8):
        nxt = getattr(target, "target_field", None) if target.remote_field is not None else None
        if nxt is None or nxt is target:
            break
        target = nxt
    return target


def python_type_for(field: models.Field) -> tuple[str, str | None] | None:
    storage = _storage_field(field)
    for klass, annotation, import_line in _PY_TYPES:
        if isinstance(storage, klass):
            return annotation, import_line
    return None


def _is_auto(field: models.Field) -> bool:
    return bool(
        isinstance(field, models.AutoField)
        or getattr(field, "auto_now", False)
        or getattr(field, "auto_now_add", False)
        or not field.editable
    )


def _has_default(field: models.Field) -> bool:
    return field.has_default() or field.null or (field.blank and field.empty_strings_allowed)


class Command(BaseCommand):
    help = "Generate msgspec schemas, async CRUD routes and tests for an existing model."

    def add_arguments(self, parser):
        parser.add_argument("model", help="Model to expose, as app_label.ModelName.")
        parser.add_argument(
            "--force", action="store_true", help="Overwrite files that already exist."
        )
        parser.add_argument(
            "--dry-run", action="store_true", help="Print the files instead of writing them."
        )

    def handle(self, *args: Any, **options: Any) -> None:
        reference = options["model"].strip()
        if "." not in reference:
            raise CommandError(
                "Pass an existing model as app_label.ModelName (for example "
                "`generate_resource shop.Product`). Define and migrate the model first; "
                "the API is generated from its fields."
            )
        try:
            model = apps.get_model(reference)
        except (LookupError, ValueError) as exc:
            raise CommandError(str(exc)) from exc

        opts = model._meta
        if getattr(opts, "pk_fields", None) and len(opts.pk_fields) != 1:
            raise CommandError(f"{opts.label} has a composite primary key; write its API by hand.")

        app_config = apps.get_app_config(opts.app_label)
        app_dir = Path(app_config.path)
        snake = camel_to_snake(model.__name__)
        files = {
            app_dir / "schemas" / f"{snake}.py": self._render_schemas(model),
            app_dir / "routes" / f"{snake}.py": self._render_routes(model, app_config.name, snake),
            app_dir / "tests" / f"test_{snake}_api.py": self._render_tests(
                model, app_config.name, snake
            ),
        }

        if options["dry_run"]:
            for path, content in files.items():
                self.stdout.write(self.style.MIGRATE_HEADING(f"# {path}"))
                self.stdout.write(content)
            return

        existing = [path for path in files if path.exists()]
        if existing and not options["force"]:
            listed = ", ".join(str(path) for path in existing)
            raise CommandError(f"Refusing to overwrite {listed}. Use --force to replace.")

        for path, content in files.items():
            path.parent.mkdir(parents=True, exist_ok=True)
            init = path.parent / "__init__.py"
            if not init.exists():
                init.write_text("", encoding="utf-8")
            path.write_text(content, encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"Created {path}"))
        self._format(list(files))

        self.stdout.write("")
        self.stdout.write("Register the routes where your BoltAPI is defined:")
        self.stdout.write(
            self.style.WARNING(
                f"    from {app_config.name}.routes.{snake} import register_{snake}_routes\n"
                f"    register_{snake}_routes(api)"
            )
        )

    @staticmethod
    def _format(paths: list[Path]) -> None:
        """Apply the project's own formatter and import order, when ruff is installed."""
        ruff = shutil.which("ruff")
        if ruff is None:
            return
        targets = [str(path) for path in paths]
        # Fixed argument lists and no shell: the paths are files this command just wrote.
        subprocess.run(  # noqa: S603  # nosec B603
            [ruff, "check", "--select", "I", "--fix", "--quiet", *targets], check=False
        )
        subprocess.run([ruff, "format", "--quiet", *targets], check=False)  # noqa: S603  # nosec B603

    # ------------------------------------------------------------------ #

    def _columns(self, model: type[models.Model]) -> list[tuple[models.Field, str, str | None]]:
        """Concrete, non-sensitive columns with a JSON-representable type."""
        columns = []
        for field in model._meta.concrete_fields:
            if is_sensitive_field(field.attname):
                continue
            mapped = python_type_for(field)
            if mapped is None:
                self.stderr.write(
                    self.style.WARNING(
                        f"{model._meta.label}.{field.name}: {type(field).__name__} is not "
                        "exposed; add it to the schema by hand if needed."
                    )
                )
                continue
            columns.append((field, *mapped))
        return columns

    def _render_schemas(self, model: type[models.Model]) -> str:
        name = model.__name__
        columns = self._columns(model)
        imports = {"import msgspec"}
        needs_annotated = False

        def annotation(field: models.Field, base: str) -> str:
            nonlocal needs_annotated
            max_length = getattr(_storage_field(field), "max_length", None)
            if base == "str" and max_length:
                needs_annotated = True
                return f"Annotated[str, msgspec.Meta(max_length={max_length})]"
            return base

        out_lines, create_required, create_optional, update_lines = [], [], [], []
        for field, base, import_line in columns:
            if import_line:
                imports.add(import_line)
            nullable = " | None" if field.null else ""
            out_lines.append(f"    {field.attname}: {base}{nullable}")
            if _is_auto(field):
                continue
            typed = f"{annotation(field, base)}{nullable}"
            if _has_default(field):
                # Omitted fields fall back to the model's own default.
                create_optional.append(f"    {field.attname}: {typed} | UnsetType = UNSET")
            else:
                create_required.append(f"    {field.attname}: {typed}")
            update_lines.append(f"    {field.attname}: {typed} | UnsetType = UNSET")

        if needs_annotated:
            imports.add("from typing import Annotated")
        if "from typing import Any" in imports and "from typing import Annotated" in imports:
            imports -= {"from typing import Any", "from typing import Annotated"}
            imports.add("from typing import Annotated, Any")

        # isort order: plain `import x` lines first, then `from x import y`.
        stdlib = sorted(i for i in imports if i != "import msgspec")
        stdlib.sort(key=lambda line: (line.startswith("from "), line))
        third_party = ["import msgspec", "from msgspec import UNSET, UnsetType"]
        header = "\n".join([*stdlib, "", *third_party] if stdlib else third_party)
        create_body = "\n".join([*create_required, *create_optional]) or "    pass"
        update_body = "\n".join(update_lines) or "    pass"
        return (
            f'"""Request and response schemas for {model._meta.label}."""\n\n'
            f"{header}\n\n\n"
            f"class {name}Create(msgspec.Struct, kw_only=True, forbid_unknown_fields=True):\n"
            f"{create_body}\n\n\n"
            f"class {name}Update(msgspec.Struct, kw_only=True, forbid_unknown_fields=True):\n"
            f'    """Partial update: only the fields that are sent are changed."""\n\n'
            f"{update_body}\n\n\n"
            f"class {name}Out(msgspec.Struct, kw_only=True):\n" + "\n".join(out_lines) + "\n"
        )

    def _render_routes(self, model: type[models.Model], app_module: str, snake: str) -> str:
        opts = model._meta
        name = model.__name__
        pk = opts.pk
        pk_type, pk_import = python_type_for(pk) or ("int", None)
        plural = slugify(str(opts.verbose_name_plural)) or f"{snake}s"
        plural_ident = plural.replace("-", "_")
        fields = "\n".join(f'    "{field.attname}",' for field, _, _ in self._columns(model))
        extra_import = f"{pk_import}\n\n" if pk_import else ""
        label = str(opts.verbose_name)
        return f'''"""API routes for {opts.label}.

Generated by `manage.py generate_resource`; edit freely. Every route requires an
authenticated caller. Add ownership or tenant scoping to the querysets before
exposing rows that belong to individual users.
"""

{extra_import}import msgspec
from django.db import IntegrityError
from django_bolt import BoltAPI
from django_bolt.auth import IsAuthenticated
from django_bolt.exceptions import HTTPException

from {app_module}.models import {name}
from {app_module}.schemas.{snake} import {name}Create, {name}Out, {name}Update
from django_lightning.native import native_json_response, native_object_response

# Columns this API returns. Listing them explicitly means a column added to the
# model later is not exposed until it is added here.
FIELDS = (
{fields}
)
DEFAULT_PAGE_SIZE = 50
MAX_PAGE_SIZE = 200
TAGS = ["{name}"]


def _out(instance: {name}) -> {name}Out:
    return {name}Out(**{{field: getattr(instance, field) for field in FIELDS}})


def _sent(payload: msgspec.Struct) -> dict:
    """Fields the client actually sent (omitted ones are left alone)."""
    sent = msgspec.structs.asdict(payload)
    return {{name: value for name, value in sent.items() if value is not msgspec.UNSET}}


def register_{snake}_routes(api: BoltAPI) -> None:
    guards = [IsAuthenticated()]

    @api.get("/api/{plural}", guards=guards, tags=TAGS, summary="List {opts.verbose_name_plural}")
    async def list_{plural_ident}(limit: int = DEFAULT_PAGE_SIZE, after: {pk_type} | None = None):
        # Keyset pagination: pass the last `{pk.attname}` of a page as `after` for the next.
        queryset = {name}.objects.order_by("{pk.attname}")
        if after is not None:
            queryset = queryset.filter({pk.attname}__gt=after)
        page_size = max(1, min(limit, MAX_PAGE_SIZE))
        return await native_json_response(queryset.values(*FIELDS)[:page_size])

    @api.get("/api/{plural}/{{item_id}}", guards=guards, tags=TAGS, summary="Retrieve a {label}")
    async def get_{snake}(item_id: {pk_type}):
        return await native_object_response(
            {name}.objects.filter(pk=item_id).values(*FIELDS), not_found="{name} not found"
        )

    @api.post(
        "/api/{plural}",
        guards=guards,
        response_model={name}Out,
        status_code=201,
        tags=TAGS,
        summary="Create a {label}",
    )
    async def create_{snake}(payload: {name}Create):
        try:
            instance = await {name}.objects.acreate(**_sent(payload))
        except IntegrityError:
            raise HTTPException(409, "{name} conflicts with an existing record") from None
        return _out(instance)

    @api.patch(
        "/api/{plural}/{{item_id}}",
        guards=guards,
        response_model={name}Out,
        tags=TAGS,
        summary="Update a {label}",
    )
    async def update_{snake}(item_id: {pk_type}, payload: {name}Update):
        instance = await {name}.objects.filter(pk=item_id).afirst()
        if instance is None:
            raise HTTPException(404, "{name} not found")
        changes = _sent(payload)
        for field, value in changes.items():
            setattr(instance, field, value)
        if changes:
            try:
                # Write only the edited columns so concurrent edits to other
                # columns are not overwritten.
                await instance.asave(update_fields=list(changes))
            except IntegrityError:
                raise HTTPException(409, "{name} conflicts with an existing record") from None
        return _out(instance)

    @api.delete(
        "/api/{plural}/{{item_id}}",
        guards=guards,
        status_code=204,
        tags=TAGS,
        summary="Delete a {label}",
    )
    async def delete_{snake}(item_id: {pk_type}):
        deleted, _ = await {name}.objects.filter(pk=item_id).adelete()
        if not deleted:
            raise HTTPException(404, "{name} not found")
'''  # nosec B608 - a Python source template, not a SQL statement

    def _render_tests(self, model: type[models.Model], app_module: str, snake: str) -> str:
        opts = model._meta
        plural = slugify(str(opts.verbose_name_plural)) or f"{snake}s"
        pk_type, _ = python_type_for(opts.pk) or ("int", None)
        sample_id = "00000000-0000-7000-8000-000000000000" if pk_type == "uuid.UUID" else "1"
        return f'''"""Access-control checks for the {opts.label} API.

Extend with behaviour tests using your project's way of authenticating a client.
"""

import pytest
from django_bolt import BoltAPI
from django_bolt.testing import TestClient

from {app_module}.routes.{snake} import register_{snake}_routes


@pytest.fixture
def client():
    api = BoltAPI()
    register_{snake}_routes(api)
    return TestClient(api)


@pytest.mark.parametrize(
    ("method", "path"),
    [
        ("get", "/api/{plural}"),
        ("get", "/api/{plural}/{sample_id}"),
        ("post", "/api/{plural}"),
        ("patch", "/api/{plural}/{sample_id}"),
        ("delete", "/api/{plural}/{sample_id}"),
    ],
)
def test_anonymous_requests_are_rejected(client, method, path):
    kwargs = {{"json": {{}}}} if method in ("post", "patch") else {{}}
    assert getattr(client, method)(path, **kwargs).status_code == 401
'''

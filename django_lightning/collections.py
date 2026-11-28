"""One-line keyset-paginated list endpoints served by the native engine."""

from __future__ import annotations

import inspect
import json
from collections.abc import Awaitable, Callable, Mapping, Sequence
from typing import Any
from urllib.parse import quote

from django.apps import apps
from django.core.exceptions import FieldDoesNotExist, ValidationError
from django.db import models, router
from django_bolt import BoltAPI, Request
from django_bolt.auth import IsAuthenticated, Requires
from django_bolt.exceptions import HTTPException

from django_lightning.native import fetch_json, raw_json_response, safe_field_names

DEFAULT_LIMIT = 100
MAX_LIMIT = 1000

Scope = Callable[[Request], Mapping[str, Any] | Awaitable[Mapping[str, Any]]]
Authorize = Callable[[Request], Any]


def staff_only() -> list[Any]:
    """Guards requiring an authenticated caller whose credential carries ``is_staff``."""
    return [IsAuthenticated(), Requires("is_staff", True)]


def resolve_model(model: type[models.Model] | str) -> type[models.Model]:
    """Accept a model class, ``"app_label.ModelName"`` or an unambiguous model name."""
    if isinstance(model, type) and issubclass(model, models.Model):
        return model
    if not isinstance(model, str):
        raise TypeError(f"model must be a Model class or a string, got {type(model).__name__}")
    if "." in model:
        return apps.get_model(model)
    matches = [m for m in apps.get_models() if m._meta.model_name == model.lower()]
    if len(matches) == 1:
        return matches[0]
    if not matches:
        raise LookupError(f"No installed model is named '{model}'.")
    labels = ", ".join(sorted(m._meta.label for m in matches))
    raise LookupError(f"Model name '{model}' is ambiguous ({labels}); use 'app_label.ModelName'.")


def _resolve_fields(
    model: type[models.Model], fields: Sequence[str] | None, exclude: Sequence[str]
) -> list[str]:
    if fields is None:
        names = safe_field_names(model, exclude)
    else:
        names = []
        for name in fields:
            try:
                field = model._meta.get_field(name)
            except FieldDoesNotExist:
                raise ValueError(f"{model._meta.label} has no field '{name}'.") from None
            attname = getattr(field, "attname", None)
            if attname is None or not getattr(field, "concrete", False):
                raise ValueError(f"'{name}' is not a concrete column of {model._meta.label}.")
            names.append(attname)
    pk_attname = model._meta.pk.attname
    if pk_attname not in names:
        # The primary key is the pagination cursor, so it is always returned.
        names.insert(0, pk_attname)
    return names


def register_native_collection(
    api: BoltAPI,
    path: str,
    model: type[models.Model] | str,
    *,
    fields: Sequence[str] | None = None,
    exclude: Sequence[str] = (),
    auth: list[Any] | None = None,
    guards: list[Any] | None = None,
    scope: Scope | None = None,
    authorize: Authorize | None = None,
    default_limit: int = DEFAULT_LIMIT,
    max_limit: int = MAX_LIMIT,
    envelope: bool = False,
    tags: list[str] | None = None,
    summary: str | None = None,
) -> None:
    """Register ``GET path`` listing ``model`` rows with keyset pagination.

    Rows are ordered by primary key and paged with ``?limit=`` and ``?after=``
    (the primary key of the last row already seen), so the cost of a page does
    not grow with how deep into the table it is. Execution and JSON encoding
    happen in the native engine, with the ORM as automatic fallback.

    **Authorization is your responsibility and defaults to closed.** Unless you
    pass ``guards``, only authenticated staff may call the endpoint. A list
    endpoint over a model exposes every row to whoever passes the guards, so for
    anything broader than staff pass a ``scope`` that restricts rows to the caller.

    Args:
        model: Model class, ``"app_label.ModelName"``, or an unambiguous model name.
        fields: Columns to return. Defaults to every concrete column whose name
            does not look sensitive (see ``LIGHTNING["SENSITIVE_FIELD_PATTERNS"]``).
            Prefer an explicit list for anything user-facing.
        exclude: Columns to leave out of the default field list.
        auth: django-bolt authentication backends (defaults to the project's
            ``BOLT_AUTHENTICATION_CLASSES``).
        guards: django-bolt guards. Defaults to :func:`staff_only`. Pass
            ``[AllowAny()]`` to make a collection public deliberately.
        scope: Callable (sync or async) taking the request and returning ORM
            filter kwargs applied to every page, e.g.
            ``lambda request: {"tenant_id": request.context["tenant_id"]}``.
        authorize: Callable (sync or async) taking the request, run before every
            query; raise ``HTTPException`` to refuse. Use it for decisions that
            need current database state. Guards are evaluated from the token's
            claims, which can be as old as the token: a staff member who was
            demoted or deactivated keeps passing ``Requires("is_staff", True)``
            until their access token expires.
        default_limit: Page size when the client sends none.
        max_limit: Upper bound for the page size.
        envelope: Return ``{"items": [...], "next_cursor": ...}`` instead of a bare
            array. Without it the cursor for the next page is sent in the
            ``X-Next-Cursor`` response header.
    """
    model_class = resolve_model(model)
    opts = model_class._meta
    pk_field = opts.pk
    if pk_field is None or len(getattr(opts, "pk_fields", [pk_field])) != 1:
        raise ValueError(f"{opts.label} needs a single-column primary key for keyset pagination.")
    if default_limit < 1 or max_limit < default_limit:
        raise ValueError("Require 1 <= default_limit <= max_limit.")

    names = _resolve_fields(model_class, fields, exclude)
    pk_attname = pk_field.attname
    pk_greater_than = f"{pk_attname}__gt"
    route_guards = staff_only() if guards is None else guards
    route_kwargs: dict[str, Any] = {
        "tags": tags or ["Native"],
        "summary": summary or f"List {opts.verbose_name_plural} (native fast path)",
        "guards": route_guards,
    }
    if auth is not None:
        route_kwargs["auth"] = auth

    async def native_collection(
        request: Request,
        limit: int = default_limit,
        after: str | None = None,
        after_id: int | None = None,
    ):
        if authorize is not None:
            decision = authorize(request)
            if inspect.isawaitable(decision):
                await decision

        page_size = max(1, min(limit, max_limit))
        queryset = model_class._default_manager.using(router.db_for_read(model_class))

        if scope is not None:
            filters = scope(request)
            if inspect.isawaitable(filters):
                filters = await filters
            queryset = queryset.filter(**dict(filters))

        cursor = after if after is not None else after_id
        if cursor is not None:
            try:
                queryset = queryset.filter(**{pk_greater_than: pk_field.to_python(cursor)})
            except (ValidationError, ValueError, TypeError):
                raise HTTPException(400, "Invalid pagination cursor.") from None

        page = queryset.order_by(pk_attname).values(*names)[:page_size]
        result = await fetch_json(page, cursor_field=pk_attname)

        # A short page is the last page: there is nothing after it.
        next_cursor = result.cursor if result.rows == page_size else None
        if envelope:
            body = b'{"items":' + result.json + b',"next_cursor":' + (next_cursor or b"null") + b"}"
            return raw_json_response(body)
        headers = None
        if next_cursor is not None:
            # The cursor is JSON; decode it to the real key and percent-encode it so
            # any key (including strings with quotes or backslashes) survives the
            # round trip through a header and back through `?after=`.
            headers = {"X-Next-Cursor": quote(str(json.loads(next_cursor)), safe="")}
        return raw_json_response(result.json, headers=headers)

    # Give each registration a distinct handler name for OpenAPI operation IDs.
    native_collection.__name__ = f"native_{opts.app_label}_{opts.model_name}_collection"
    native_collection.__qualname__ = native_collection.__name__
    api.get(path, **route_kwargs)(native_collection)

"""Rust-native query fast path.

Hand any Django queryset to :func:`native_json_response` and the query is
executed and serialized to JSON in Rust::

    @api.get("/api/orders")
    async def orders(request, status: str = "open"):
        queryset = Order.objects.filter(status=status).values("id", "total", "placed_at")[:100]
        return await native_json_response(queryset)

Django still builds the SQL (filters, joins, annotations, slicing all work as
usual), but the database round trip runs on the extension's own Tokio runtime and
connection pool, and rows are written straight into a JSON byte buffer. No model
instances or dicts are created, no Python JSON encoder runs, and no worker thread
is occupied while the database works.

The fast path is an optimization, never a requirement. If the extension is not
installed, the database backend is not PostgreSQL or SQLite, or a query uses a
column or parameter type the engine does not handle, the same queryset is served
through the regular ORM and the response is equivalent.

Native queries run on their own connections, which has two consequences:

- They see committed data only (like a read replica). Use the ORM for reads that
  must observe writes made earlier in the same open transaction.
- They do not inherit session state set on Django's connection. If your project
  switches ``search_path`` per tenant, uses ``SET ROLE``, or relies on session
  variables for row-level security, the native pool does not see any of that:
  keep such queries on the ORM (set ``LIGHTNING["NATIVE_ENABLED"] = False`` to do
  so globally) or express the scoping in the queryset itself.
"""

from __future__ import annotations

import asyncio
import datetime as dt
import decimal
import functools
import json
import logging
import re
import uuid
from collections import OrderedDict
from collections.abc import Awaitable, Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any
from urllib.parse import quote, urlencode

import msgspec
from django.conf import settings
from django.core.exceptions import EmptyResultSet, FieldError
from django.db import connections, models
from django.db.models.expressions import Col
from django.db.models.query import ModelIterable, QuerySet, ValuesIterable
from django_bolt import Response
from django_bolt.exceptions import HTTPException

from django_lightning.conf import get_setting

try:
    from django_lightning import _native
except ImportError:  # extension not built: every helper falls back to the ORM
    _native = None  # type: ignore[assignment]

logger = logging.getLogger("django_lightning.native")

HAS_NATIVE = _native is not None

__all__ = [
    "HAS_NATIVE",
    "NativeResult",
    "close_pools",
    "fetch_json",
    "fetch_json_sync",
    "is_native_available",
    "is_sensitive_field",
    "native_async",
    "native_db_url",
    "native_json",
    "native_json_response",
    "native_object_response",
    "native_version",
    "pool_stats",
    "raw_json_response",
    "run_native",
    "safe_field_names",
]


def is_native_available() -> bool:
    """Whether the compiled extension is importable in this environment."""
    return HAS_NATIVE


def native_version() -> str | None:
    """Version of the compiled extension, or ``None`` when it is not installed."""
    return _native.version() if _native is not None else None


class _UnsupportedQueryError(Exception):
    """Raised while planning a query the engine cannot serve; triggers the ORM path."""


@dataclass(frozen=True, slots=True)
class NativeResult:
    """Encoded result of a query.

    Attributes:
        json: The response body. A JSON array of objects, or for ``one=True`` a
            single object (``null`` when no row matched).
        rows: Number of rows encoded.
        cursor: JSON encoding of ``cursor_field`` in the last row, if requested.
        native: ``True`` if Rust served it, ``False`` if the ORM fallback did.
    """

    json: bytes
    rows: int
    cursor: bytes | None
    native: bool


# --------------------------------------------------------------------------- #
# Sensitive columns
# --------------------------------------------------------------------------- #


def is_sensitive_field(name: str) -> bool:
    """Whether a column name looks like it holds a credential or secret."""
    lowered = name.lower()
    return any(pattern in lowered for pattern in get_setting("SENSITIVE_FIELD_PATTERNS"))


def safe_field_names(model: type[models.Model], exclude: Sequence[str] = ()) -> list[str]:
    """Concrete column attnames of ``model`` minus sensitive and excluded ones.

    This is the default field list for native model collections. It is a safety
    net, not an access-control system: list the fields you intend to expose.
    """
    excluded = set(exclude)
    return [
        field.attname
        for field in model._meta.concrete_fields
        if field.attname not in excluded
        and field.name not in excluded
        and not is_sensitive_field(field.attname)
    ]


# --------------------------------------------------------------------------- #
# Database URL
# --------------------------------------------------------------------------- #

# libpq-style options that are forwarded to the native pool when present in
# DATABASES[alias]["OPTIONS"].
_PG_FORWARDED_OPTIONS = ("sslmode", "sslrootcert", "sslcert", "sslkey", "options")


def _db_url_from_settings(db: Mapping[str, Any]) -> str:
    engine = db.get("ENGINE", "")

    if engine.endswith("sqlite3"):
        name = str(db.get("NAME") or "")
        if not name or name == ":memory:" or "mode=memory" in name:
            raise _UnsupportedQueryError(
                "in-memory SQLite databases are private to the Python process"
            )
        if name.startswith("file:"):
            return f"sqlite:{name}"
        return "sqlite://" + quote(name.replace("\\", "/"), safe="/:")

    if "postgresql" in engine or "postgis" in engine:
        database = db.get("NAME")
        if not database:
            raise _UnsupportedQueryError("the database has no NAME")
        user = quote(str(db.get("USER") or ""), safe="")
        password = quote(str(db.get("PASSWORD") or ""), safe="")
        host = str(db.get("HOST") or "")
        port = db.get("PORT") or 5432
        credentials = ""
        if user:
            credentials = f"{user}:{password}@" if password else f"{user}@"

        query: dict[str, str] = {}
        options = db.get("OPTIONS") or {}
        for key in _PG_FORWARDED_OPTIONS:
            if options.get(key):
                query[key] = str(options[key])

        if host.startswith("/"):
            # Unix-domain socket directory.
            query["host"] = host
            authority = f"{credentials}localhost:{port}"
        else:
            if ":" in host and not host.startswith("["):
                host = f"[{host}]"  # bare IPv6 literal
            authority = f"{credentials}{host or 'localhost'}:{port}"

        url = f"postgres://{authority}/{quote(str(database), safe='')}"
        return f"{url}?{urlencode(query)}" if query else url

    raise _UnsupportedQueryError(
        f"database engine '{engine}' is not supported by the native engine"
    )


_url_cache: dict[tuple[Any, ...], str] = {}


def _cached_db_url(db: Mapping[str, Any]) -> str:
    # Keyed on the values that make up the URL, so a test runner swapping in a
    # test database (which mutates NAME in place) gets a fresh URL.
    options = db.get("OPTIONS") or {}
    key = (
        db.get("ENGINE"),
        str(db.get("NAME")),
        db.get("USER"),
        db.get("PASSWORD"),
        db.get("HOST"),
        db.get("PORT"),
        tuple(str(options.get(option, "")) for option in _PG_FORWARDED_OPTIONS),
    )
    url = _url_cache.get(key)
    if url is None:
        url = _db_url_from_settings(db)
        if len(_url_cache) < 64:
            _url_cache[key] = url
    return url


def native_db_url(using: str = "default") -> str:
    """Connection URL the native engine uses for a Django database alias.

    Built from the live connection settings, so it follows the test database
    when the test runner has swapped one in. The URL contains the password; do
    not log it.
    """
    try:
        return _db_url_from_settings(connections[using].settings_dict)
    except _UnsupportedQueryError as exc:
        raise ValueError(str(exc)) from None


_configured_urls: set[str] = set()


def _ensure_pool_configured(url: str) -> None:
    if url in _configured_urls or _native is None:
        return
    prepared = bool(get_setting("NATIVE_PREPARED_STATEMENTS"))
    statement_timeout = get_setting("NATIVE_STATEMENT_TIMEOUT_MS")
    if statement_timeout == "auto":
        # A client-side deadline alone abandons the query but leaves it running on
        # the server, holding its connection. Have the server cancel it shortly
        # after the client gives up. Skipped behind a transaction-mode pooler,
        # which rejects startup options it does not know.
        query_timeout = get_setting("NATIVE_QUERY_TIMEOUT_MS")
        statement_timeout = int(query_timeout) + 1_000 if prepared and query_timeout else None
    _native.configure_pool(
        url,
        max_connections=int(get_setting("NATIVE_MAX_CONNECTIONS")),
        acquire_timeout_ms=int(get_setting("NATIVE_ACQUIRE_TIMEOUT_MS")),
        statement_timeout_ms=statement_timeout,
        statement_cache_capacity=None if prepared else 0,
    )
    _configured_urls.add(url)


def pool_stats() -> list[dict[str, Any]]:
    """Occupancy of the native connection pools (never includes credentials)."""
    return list(_native.pool_stats()) if _native is not None else []


def close_pools() -> None:
    """Close the native connection pools; they reopen on the next query."""
    if _native is not None:
        _native.close_pools()
    _configured_urls.clear()


# --------------------------------------------------------------------------- #
# Queryset -> query plan
# --------------------------------------------------------------------------- #

# Ordered most-specific first: DateTimeField subclasses DateField, and the
# auto/positive integer fields subclass IntegerField.
_FIELD_KINDS: tuple[tuple[type[models.Field], str], ...] = (
    (models.BooleanField, "bool"),
    (models.IntegerField, "int"),
    (models.FloatField, "float"),
    (models.DecimalField, "decimal"),
    (models.DateTimeField, "datetime"),
    (models.DateField, "date"),
    (models.TimeField, "time"),
    (models.UUIDField, "uuid"),
    (models.JSONField, "json"),
    (models.BinaryField, "bytes"),
    (models.GenericIPAddressField, "str"),
    (models.CharField, "str"),
    (models.TextField, "str"),
    (models.FileField, "str"),
    (models.FilePathField, "str"),
)

_UNIX_EPOCH_UTC = dt.datetime(1970, 1, 1, tzinfo=dt.UTC)
_UNIX_EPOCH_NAIVE = dt.datetime(1970, 1, 1)
_UNIX_EPOCH_ORDINAL = dt.date(1970, 1, 1).toordinal()
_MICROSECOND = dt.timedelta(microseconds=1)
_PLAIN_PARAM_TYPES = frozenset({type(None), bool, int, float, str, bytes})

# Bind parameter ceilings: 16-bit count in the PostgreSQL protocol, and SQLite's
# default SQLITE_MAX_VARIABLE_NUMBER. Django's own drivers interpolate or chunk
# beyond these, so larger queries are left to the ORM.
_MAX_BIND_PARAMETERS = {"postgresql": 65_535, "sqlite": 32_766}

# Functions Django implements in Python and registers per SQLite connection.
_SQLITE_PYTHON_FUNCTION = re.compile(r"\bdjango_\w+\s*\(|\bREGEXP\b", re.IGNORECASE)

# SQLSTATEs meaning "the server could not resolve a parameter or operator type".
# They are raised before any row is read, the statement is a SELECT, and the ORM
# path (text-format parameters) may still succeed, so retrying there is safe.
_TYPE_RESOLUTION_SQLSTATES = frozenset({"42883", "42804", "42P18", "22P02", "22P03", "42846"})


def _has_custom_conversion(field: models.Field) -> bool:
    """Whether a third-party field transforms values on the way out of the database.

    Such fields (encrypted fields, money types, custom enums, ...) rely on
    ``from_db_value``/converters that only run in the ORM. Serving their raw
    column value natively would change the response, so they must fall back.
    """
    for klass in type(field).__mro__:
        if klass.__module__.startswith("django."):
            return False
        if "from_db_value" in klass.__dict__ or "get_db_converters" in klass.__dict__:
            return True
    return False


def _field_kind(field: models.Field, vendor: str) -> tuple[str, int | None]:
    # A relation is stored as the column type of the field it points at.
    seen = 0
    while getattr(field, "remote_field", None) is not None and seen < 8:
        target = getattr(field, "target_field", None)
        if target is None or target is field:
            break
        field, seen = target, seen + 1

    generated_output = getattr(field, "output_field", None)
    if isinstance(field, models.GeneratedField) and generated_output is not None:
        field = generated_output

    if _has_custom_conversion(field):
        raise _UnsupportedQueryError(f"{type(field).__name__} converts values in Python")

    for klass, kind in _FIELD_KINDS:
        if isinstance(field, klass):
            if kind == "decimal":
                places = getattr(field, "decimal_places", None)
                if places is None and vendor != "postgresql":
                    raise _UnsupportedQueryError(
                        "decimal expression without a declared scale on SQLite"
                    )
                return kind, places if places is None or 0 <= places <= 255 else None
            return kind, None

    if vendor == "postgresql":
        # PostgreSQL reports exact column types; let the engine decide and report
        # back if it cannot render one (arrays work, hstore/ranges fall back).
        return "auto", None
    raise _UnsupportedQueryError(f"{type(field).__name__} has no native representation on {vendor}")


def _expression_kind(expression: Any, vendor: str) -> tuple[str, int | None]:
    try:
        field = expression.output_field
    except (FieldError, AttributeError):
        if vendor == "postgresql":
            return "auto", None
        raise _UnsupportedQueryError("expression without a resolvable output type") from None
    kind, scale = _field_kind(field, vendor)
    if vendor == "sqlite" and not isinstance(expression, Col):
        if kind == "decimal":
            # SQLite stores decimals as floats. The ORM rounds plain columns to the
            # field's scale but converts computed values (SUM, arithmetic) with 15
            # significant digits; only the former can be reproduced exactly here.
            raise _UnsupportedQueryError("computed decimal expression on SQLite")
        if kind == "json":
            # A key transform returns the bare SQL value (text, number), not a JSON
            # document, and the ORM decodes it with its own rules.
            raise _UnsupportedQueryError("JSON key transform on SQLite")
    return kind, scale


def _normalize_param(value: Any, vendor: str) -> Any:
    """Convert a compiled SQL parameter into a form the engine can bind."""
    if type(value) in _PLAIN_PARAM_TYPES:
        return value
    # Enum members and other subclasses of the primitives (TextChoices, IntEnum).
    if isinstance(value, bool):
        return bool(value)
    if isinstance(value, int):
        return int(value)
    if isinstance(value, float):
        return float(value)
    if isinstance(value, str):
        return str(value)
    if isinstance(value, bytes | bytearray | memoryview):
        return bytes(value)

    if vendor != "postgresql":
        # Django's SQLite backend has already turned almost everything into text.
        # What is left are the types it leaves to adapters registered on the
        # sqlite3 driver; apply the same conversions those adapters would.
        if isinstance(value, decimal.Decimal):
            return str(value)
        if isinstance(value, dt.datetime):
            return value.isoformat(" ")
        if isinstance(value, dt.date):
            return value.isoformat()
        raise _UnsupportedQueryError(f"{type(value).__name__} parameter on {vendor}")

    if isinstance(value, dt.datetime):
        if value.tzinfo is not None:
            return ("tstz", (value - _UNIX_EPOCH_UTC) // _MICROSECOND)
        return ("ts", (value - _UNIX_EPOCH_NAIVE) // _MICROSECOND)
    if isinstance(value, dt.date):
        return ("date", value.toordinal() - _UNIX_EPOCH_ORDINAL)
    if isinstance(value, dt.time):
        if value.tzinfo is not None:
            raise _UnsupportedQueryError("timezone-aware time parameter")
        micros = ((value.hour * 60 + value.minute) * 60 + value.second) * 1_000_000
        return ("time", micros + value.microsecond)
    if isinstance(value, decimal.Decimal):
        if not value.is_finite():
            raise _UnsupportedQueryError("non-finite decimal parameter")
        return ("num", format(value, "f"))
    if isinstance(value, uuid.UUID):
        return ("uuid", value.bytes)
    if isinstance(value, list | tuple):
        items = list(value)
        if items and all(type(item) is int for item in items):
            return ("ints", items)
        if items and all(type(item) is str for item in items):
            return ("strs", items)
        raise _UnsupportedQueryError("array parameter that is not a non-empty list of int or str")
    if type(value).__name__ in ("Jsonb", "Json") and hasattr(value, "obj"):
        # psycopg's JSON wrappers, produced by JSONField lookups.
        dumps = getattr(value, "dumps", None) or json.dumps
        return ("json", dumps(value.obj))
    raise _UnsupportedQueryError(f"{type(value).__name__} parameter")


def _model_field_names(queryset: QuerySet) -> list[str]:
    """Column attnames a model queryset would load, minus sensitive ones."""
    model = queryset.model
    names, deferring = queryset.query.deferred_loading
    selected: list[str] = []
    for field in model._meta.concrete_fields:
        listed = field.name in names or field.attname in names
        if deferring:
            if listed:
                continue
        elif names and not listed and not field.primary_key:
            continue
        # A sensitive column is only returned when `.only()` names it explicitly.
        if is_sensitive_field(field.attname) and not (listed and not deferring):
            continue
        selected.append(field.attname)
    return selected


def _values_queryset(queryset: QuerySet) -> QuerySet:
    """Normalize to a ``.values()`` queryset: the shape both paths serialize."""
    if not isinstance(queryset, QuerySet):
        raise TypeError(f"expected a QuerySet, got {type(queryset).__name__}")
    iterable = queryset._iterable_class
    if issubclass(iterable, ValuesIterable):
        return queryset
    if issubclass(iterable, ModelIterable):
        if queryset._prefetch_related_lookups:  # type: ignore[attr-defined]
            raise TypeError(
                "prefetch_related() cannot be serialized by the native path; select the "
                "related columns with .values('relation__field') instead"
            )
        return queryset.values(*_model_field_names(queryset))
    raise TypeError(
        "the native path serializes rows as JSON objects; use .values(...) instead of "
        ".values_list(...)"
    )


def _result_names(queryset: QuerySet) -> list[str]:
    query = queryset.query
    if query.selected:
        return list(query.selected)
    # Mirrors ValuesIterable: extra(select=...) columns always come first.
    return [*query.extra_select, *query.values_select, *query.annotation_select]


@dataclass(frozen=True, slots=True)
class _Plan:
    url: str
    sql: str
    params: list[Any]
    columns: list[tuple[str, str, int | None]]


_EMPTY = object()

# SQL statements the engine has reported it cannot serve. Remembering them
# avoids paying for a failed native attempt on every request.
_unsupported_sql: OrderedDict[str, None] = OrderedDict()
_UNSUPPORTED_CACHE_SIZE = 512


# Output column descriptions per query shape (database alias, SQL text, names).
_columns_by_shape: OrderedDict[tuple[str, str, tuple[str, ...]], list[tuple[str, str, int | None]]]
_columns_by_shape = OrderedDict()
_SHAPE_CACHE_SIZE = 2048


def _remember_unsupported(sql: str, reason: object) -> None:
    if sql not in _unsupported_sql:
        logger.info("Serving a query through the ORM instead of the native path: %s", reason)
    _unsupported_sql[sql] = None
    _unsupported_sql.move_to_end(sql)
    while len(_unsupported_sql) > _UNSUPPORTED_CACHE_SIZE:
        _unsupported_sql.popitem(last=False)


def _plan(queryset: QuerySet) -> _Plan | object | None:
    """Compile a ``.values()`` queryset. ``None`` means "use the ORM"."""
    if _native is None or not get_setting("NATIVE_ENABLED"):
        return None

    using = queryset.db
    connection = connections[using]
    vendor = connection.vendor
    try:
        if vendor not in ("postgresql", "sqlite"):
            raise _UnsupportedQueryError(f"database vendor '{vendor}'")
        if vendor == "postgresql" and not settings.USE_TZ:
            # Without USE_TZ, Django runs its connection in TIME_ZONE and reads
            # naive local datetimes; the native pool runs in UTC.
            raise _UnsupportedQueryError("USE_TZ = False on PostgreSQL")
        url = _cached_db_url(connection.settings_dict)

        compiler = queryset.query.get_compiler(using=using)
        try:
            sql, params = compiler.as_sql()
        except EmptyResultSet:
            return _EMPTY
        if sql in _unsupported_sql:
            return None
        if getattr(compiler, "has_extra_select", False):
            # DISTINCT with ORDER BY on unselected columns: Django appends hidden
            # columns to the select list and strips them from each row itself.
            raise _UnsupportedQueryError("query selects hidden ordering columns")
        if len(params) > _MAX_BIND_PARAMETERS[vendor]:
            raise _UnsupportedQueryError("more bind parameters than the wire protocol allows")
        if vendor == "sqlite" and _SQLITE_PYTHON_FUNCTION.search(sql):
            # Date/time extraction, regex and similar lookups compile to functions
            # that Django registers in Python on its own SQLite connections only.
            raise _UnsupportedQueryError("query uses a Python-defined SQLite function")

        # The same SQL text with the same output names always has the same column
        # kinds, so they are derived once per query shape, not once per request.
        names = _result_names(queryset)
        shape = (using, sql, tuple(names))
        columns = _columns_by_shape.get(shape)
        if columns is None:
            select = compiler.select
            if len(select) != len(names):
                raise _UnsupportedQueryError(
                    "select list does not match the declared result columns"
                )
            columns = [
                (name, *_expression_kind(select[index][0], vendor))
                for index, name in enumerate(names)
            ]
            if len(_columns_by_shape) >= _SHAPE_CACHE_SIZE:
                _columns_by_shape.popitem(last=False)
            _columns_by_shape[shape] = columns
        bound = [_normalize_param(param, vendor) for param in params]
    except _UnsupportedQueryError as exc:
        logger.debug("Native path not used: %s", exc)
        return None

    _ensure_pool_configured(url)
    return _Plan(url=url, sql=sql, params=bound, columns=columns)


def _cursor_index(plan: _Plan, cursor_field: str | None) -> int | None:
    if cursor_field is None:
        return None
    for index, column in enumerate(plan.columns):
        if column[0] == cursor_field:
            return index
    raise ValueError(f"cursor_field '{cursor_field}' is not one of the selected columns")


def _fetch_kwargs(plan: _Plan, one: bool, cursor_field: str | None) -> dict[str, Any]:
    return {
        "one": one,
        "cursor_column": _cursor_index(plan, cursor_field),
        "utc": bool(settings.USE_TZ),
        "persistent": bool(get_setting("NATIVE_PREPARED_STATEMENTS")),
        "timeout_ms": get_setting("NATIVE_QUERY_TIMEOUT_MS"),
    }


def _should_fall_back(plan: _Plan, exc: Exception) -> bool:
    """Decide whether a native failure is one the ORM path can still serve."""
    if _native is None:
        return False
    if isinstance(exc, _native.NativeUnsupportedError):
        _remember_unsupported(plan.sql, exc)
        return True
    if isinstance(exc, _native.NativeDecodeError):
        # The rows could not be rendered. Nothing has been sent to the client, so
        # the ORM can still answer; this is logged loudly because it means the
        # engine met data or a type it should have declined up front.
        logger.warning("Native engine could not render a result; using the ORM: %s", exc)
        _remember_unsupported(plan.sql, exc)
        return True
    if isinstance(exc, _native.NativeDatabaseError):
        message = str(exc.args[0]) if exc.args else ""
        sqlstate = exc.args[1] if len(exc.args) > 1 else None
        if sqlstate in _TYPE_RESOLUTION_SQLSTATES or "no such function" in message:
            _remember_unsupported(plan.sql, f"SQLSTATE {sqlstate}: {message}")
            return True
    return False


def _plain_decimals(rows: list[dict[str, Any]]) -> None:
    """Render decimals in plain notation (``0.0000001``, never ``1E-7``), in place.

    The engine writes decimals exactly as the database prints them. Python's
    ``str(Decimal)`` switches to scientific notation for small values, which many
    JSON clients do not parse as a decimal string, so the ORM path is normalized
    to the same plain form.
    """
    if not rows:
        return
    columns = [key for key, value in rows[0].items() if isinstance(value, decimal.Decimal)]
    # A column that is NULL in the first row may still hold decimals further down.
    columns += [key for key, value in rows[0].items() if value is None]
    for key in columns:
        for row in rows:
            value = row[key]
            if isinstance(value, decimal.Decimal) and value.is_finite():
                row[key] = format(value, "f")


def _encode_rows(rows: list[dict[str, Any]], one: bool, cursor_field: str | None) -> NativeResult:
    if cursor_field is not None and rows and cursor_field not in rows[-1]:
        raise ValueError(f"cursor_field '{cursor_field}' is not one of the selected columns")
    _plain_decimals(rows)
    cursor = msgspec.json.encode(rows[-1][cursor_field]) if cursor_field and rows else None
    if one:
        body = msgspec.json.encode(rows[0]) if rows else b"null"
        return NativeResult(body, min(len(rows), 1), cursor, native=False)
    return NativeResult(msgspec.json.encode(rows), len(rows), cursor, native=False)


def _prepare(queryset: QuerySet, one: bool) -> QuerySet:
    values = _values_queryset(queryset)
    if one and not values.query.is_sliced:
        values = values[:1]
    return values


async def fetch_json(
    queryset: QuerySet,
    *,
    one: bool = False,
    cursor_field: str | None = None,
) -> NativeResult:
    """Execute ``queryset`` and return its rows as JSON bytes.

    Args:
        queryset: A model queryset or a ``.values()`` queryset. Model querysets
            are serialized as their loaded columns (respecting ``only``/``defer``)
            with sensitive columns removed.
        one: Return the first row as a JSON object (``null`` if none) instead of
            an array.
        cursor_field: Also return the JSON-encoded value of this column from the
            last row, for building a keyset pagination cursor.
    """
    values = _prepare(queryset, one)
    plan = _plan(values)
    if plan is _EMPTY:
        return NativeResult(b"null" if one else b"[]", 0, None, native=False)
    if isinstance(plan, _Plan) and _native is not None:
        try:
            body, rows, cursor = await _native.fetch(
                plan.url,
                plan.sql,
                plan.params,
                plan.columns,
                **_fetch_kwargs(plan, one, cursor_field),
            )
            return NativeResult(body, rows, cursor, native=True)
        except _native.NativeError as exc:
            if not _should_fall_back(plan, exc):
                raise
    return _encode_rows([row async for row in values], one, cursor_field)


def fetch_json_sync(
    queryset: QuerySet,
    *,
    one: bool = False,
    cursor_field: str | None = None,
) -> NativeResult:
    """Synchronous :func:`fetch_json` for sync views, commands and scripts.

    Inside ``transaction.atomic()`` the ORM is used so the read observes the
    transaction's own uncommitted writes.
    """
    values = _prepare(queryset, one)
    in_transaction = connections[values.db].in_atomic_block
    plan = None if in_transaction else _plan(values)
    if plan is _EMPTY:
        return NativeResult(b"null" if one else b"[]", 0, None, native=False)
    if isinstance(plan, _Plan) and _native is not None:
        try:
            body, rows, cursor = _native.fetch_blocking(
                plan.url,
                plan.sql,
                plan.params,
                plan.columns,
                **_fetch_kwargs(plan, one, cursor_field),
            )
            return NativeResult(body, rows, cursor, native=True)
        except _native.NativeError as exc:
            if not _should_fall_back(plan, exc):
                raise
    return _encode_rows(list(values), one, cursor_field)


# --------------------------------------------------------------------------- #
# Responses
# --------------------------------------------------------------------------- #


def raw_json_response(
    raw_json: bytes,
    status_code: int = 200,
    headers: dict[str, str] | None = None,
) -> Response:
    """Wrap pre-encoded JSON bytes in a response without re-serializing them."""
    return Response(raw_json, status_code=status_code, headers=headers)


async def native_json_response(
    queryset: QuerySet,
    *,
    status_code: int = 200,
    headers: dict[str, str] | None = None,
) -> Response:
    """Serve ``queryset`` as a JSON array. Slice the queryset to bound the page."""
    result = await fetch_json(queryset)
    return raw_json_response(result.json, status_code=status_code, headers=headers)


async def native_object_response(
    queryset: QuerySet,
    *,
    status_code: int = 200,
    headers: dict[str, str] | None = None,
    not_found: str = "Not found",
) -> Response:
    """Serve the first row of ``queryset`` as a JSON object, or 404 if there is none."""
    result = await fetch_json(queryset, one=True)
    if result.rows == 0:
        raise HTTPException(404, not_found)
    return raw_json_response(result.json, status_code=status_code, headers=headers)


# --------------------------------------------------------------------------- #
# Helpers for your own PyO3 functions
# --------------------------------------------------------------------------- #


def native_async[**P, R](func: Callable[P, R]) -> Callable[P, Awaitable[R]]:
    """Run a blocking extension function in a worker thread and await its result.

    Use for CPU-bound Rust functions that release the GIL (``py.detach``): the
    event loop keeps serving requests while they run. Type hints are preserved.
    """

    @functools.wraps(func)
    async def wrapper(*args: P.args, **kwargs: P.kwargs) -> R:
        return await asyncio.to_thread(func, *args, **kwargs)

    return wrapper


def native_json[In, Out](
    func: Callable[[bytes], bytes],
    response_type: type[Out],
) -> Callable[[In], Awaitable[Out]]:
    """Wrap a ``bytes -> bytes`` extension function as a typed JSON call.

    The argument is encoded with msgspec, passed to Rust as a byte buffer, and the
    returned bytes are decoded and validated as ``response_type``.
    """

    async def wrapper(payload: In) -> Out:
        output = await asyncio.to_thread(func, msgspec.json.encode(payload))
        return msgspec.json.decode(output, type=response_type)

    return wrapper


async def run_native[R](func: Callable[..., R], *args: Any, **kwargs: Any) -> R:
    """Call a blocking extension function in a worker thread."""
    return await asyncio.to_thread(func, *args, **kwargs)

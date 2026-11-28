"""The native engine must return exactly what the ORM returns, for every query shape.

Each case runs the same queryset through the Rust path and through the ORM
fallback and compares the decoded JSON. Run against SQLite by default and against
PostgreSQL when ``DATABASE_URL`` points at one.
"""

import datetime as dt
import json
import uuid
from decimal import Decimal

import pytest
from django.db import connection
from django.db.models import Count, F, Max, Q, Sum, Value
from django.db.models.functions import Concat, Upper

from django_lightning import native
from django_lightning.native import (
    _db_url_from_settings,
    _encode_rows,
    _prepare,
    fetch_json,
    fetch_json_sync,
    is_native_available,
    is_sensitive_field,
    raw_json_response,
    safe_field_names,
)
from tests.sampleapp.models import Category, Product, Ticket, Vault

pytestmark = [
    pytest.mark.django_db(transaction=True),
    pytest.mark.skipif(not is_native_available(), reason="native extension not built"),
]

UTC = dt.UTC
IS_POSTGRES = connection.vendor == "postgresql"


@pytest.fixture
def catalog():
    tools = Category.objects.create(name="Tools")
    toys = Category.objects.create(name="Toys ✓")
    products = [
        Product.objects.create(
            category=tools,
            name='Hammer "Pro"',
            description="Heavy\nduty\ttool with 100% steel",
            status=Product.Status.LIVE,
            price=Decimal("12.50"),
            weight=1.25,
            quantity=7,
            views=5_000_000_000,
            is_active=True,
            released_on=dt.date(2024, 2, 29),
            available_from=dt.time(9, 30),
            created_at=dt.datetime(2026, 7, 27, 12, 0, 0, tzinfo=UTC),
            attributes={"tags": ["a", "b"], "nested": {"k": None, "n": 1.5}},
            thumbnail=b"\x00\x01binary\xff",
            origin_ip="192.168.1.5",
            api_token="tok_secret_1",
        ),
        Product.objects.create(
            category=toys,
            name="Rubber duck",
            status=Product.Status.DRAFT,
            price=Decimal("3.00"),
            weight=None,
            quantity=0,
            is_active=False,
            released_on=None,
            available_from=dt.time(23, 59, 59, 999999),
            created_at=dt.datetime(2026, 7, 28, 8, 30, 0, 250000, tzinfo=UTC),
            attributes=[1, "two", {"three": 3}],
            thumbnail=None,
            origin_ip="2001:db8::1",
            api_token="tok_secret_2",
        ),
        Product.objects.create(
            category=None,
            name="Ünïcødé — 日本語 🚀",
            description="",
            status=Product.Status.LIVE,
            price=Decimal("0.10"),
            weight=0.0,
            quantity=-3,
            is_active=True,
            released_on=dt.date(1999, 12, 31),
            available_from=None,
            created_at=dt.datetime(2020, 1, 1, tzinfo=UTC),
            attributes={},
            thumbnail=b"",
            origin_ip=None,
            api_token="",
        ),
    ]
    return {"tools": tools, "toys": toys, "products": products}


async def assert_parity(queryset, *, one=False, expect_native=True):
    """Run both paths and require identical decoded JSON."""
    fast = await fetch_json(queryset, one=one)
    assert fast.native is expect_native, "unexpected execution path"
    values = _prepare(queryset, one)
    slow = _encode_rows([row async for row in values], one, None)
    decoded = json.loads(fast.json)
    assert decoded == json.loads(slow.json)
    assert fast.rows == slow.rows
    return decoded


ALL_COLUMNS = (
    "id",
    "public_id",
    "category_id",
    "name",
    "description",
    "status",
    "price",
    "weight",
    "quantity",
    "views",
    "is_active",
    "released_on",
    "available_from",
    "created_at",
    "attributes",
    "thumbnail",
    "origin_ip",
)


async def test_every_column_type_matches_the_orm(catalog):
    rows = await assert_parity(Product.objects.order_by("id").values(*ALL_COLUMNS))
    assert len(rows) == 3
    first = rows[0]
    assert first["name"] == 'Hammer "Pro"'
    assert first["price"] == "12.50"
    assert first["is_active"] is True
    assert first["views"] == 5_000_000_000
    assert first["created_at"] == "2026-07-27T12:00:00Z"
    assert first["released_on"] == "2024-02-29"
    assert first["available_from"] == "09:30:00"
    assert first["attributes"] == {"tags": ["a", "b"], "nested": {"k": None, "n": 1.5}}
    assert first["origin_ip"] == "192.168.1.5"
    assert uuid.UUID(first["public_id"]).version == 7
    assert rows[1]["created_at"] == "2026-07-28T08:30:00.250000Z"
    assert rows[1]["available_from"] == "23:59:59.999999"
    assert rows[1]["weight"] is None
    assert rows[1]["attributes"] == [1, "two", {"three": 3}]
    assert rows[2]["name"] == "Ünïcødé — 日本語 🚀"
    assert rows[2]["category_id"] is None


@pytest.mark.parametrize(
    "build",
    [
        lambda c: Product.objects.filter(name='Hammer "Pro"'),
        lambda c: Product.objects.filter(quantity__gte=0, is_active=True),
        lambda c: Product.objects.filter(price__gt=Decimal("3.00")),
        lambda c: Product.objects.filter(price__in=[Decimal("3.00"), Decimal("0.10")]),
        lambda c: Product.objects.filter(views__gt=4_000_000_000),
        lambda c: Product.objects.filter(weight__lt=1.0),
        lambda c: Product.objects.filter(released_on__gte=dt.date(2000, 1, 1)),
        lambda c: Product.objects.filter(released_on__year=1999),
        lambda c: Product.objects.filter(created_at__lt=dt.datetime(2026, 7, 28, tzinfo=UTC)),
        lambda c: Product.objects.filter(available_from__gte=dt.time(12, 0)),
        lambda c: Product.objects.filter(public_id=c["products"][1].public_id),
        lambda c: Product.objects.filter(status=Product.Status.LIVE),
        lambda c: Product.objects.filter(category__isnull=True),
        lambda c: Product.objects.filter(category=c["tools"]),
        lambda c: Product.objects.filter(category__name__startswith="Toy"),
        lambda c: Product.objects.filter(id__in=[p.id for p in c["products"][:2]]),
        lambda c: Product.objects.filter(description__contains="100%"),
        lambda c: Product.objects.filter(name__icontains="DUCK"),
        lambda c: Product.objects.filter(Q(quantity__lt=0) | Q(name__endswith="duck")),
        lambda c: Product.objects.exclude(is_active=True),
        lambda c: (
            Product.objects.filter(attributes__tags__contains="a")
            if IS_POSTGRES
            else Product.objects.filter(attributes__nested__n=1.5)
        ),
        lambda c: Product.objects.filter(name="no such product"),
    ],
)
async def test_filters_bind_every_parameter_type(catalog, build):
    await assert_parity(build(catalog).order_by("id").values(*ALL_COLUMNS))


async def test_parameter_types_without_a_binding_fall_back(catalog):
    # On PostgreSQL the driver wraps IP addresses in its own type, which the engine
    # does not bind; the query is served by the ORM with the same result.
    rows = await assert_parity(
        Product.objects.filter(origin_ip="192.168.1.5").values("id", "origin_ip"),
        expect_native=not IS_POSTGRES,
    )
    assert rows == [{"id": catalog["products"][0].pk, "origin_ip": "192.168.1.5"}]


async def test_joins_annotations_and_expressions(catalog):
    rows = await assert_parity(
        Product.objects.order_by("id").values("id", "name", "category__name", "category__id")
    )
    assert rows[0]["category__name"] == "Tools"
    assert rows[2]["category__name"] is None

    await assert_parity(
        Category.objects.annotate(n=Count("products"), newest=Max("products__created_at"))
        .order_by("name")
        .values("name", "n", "newest")
    )
    await assert_parity(
        Product.objects.annotate(
            double=F("quantity") * 2,
            label=Concat(Upper("name"), Value(" / 100% "), "status"),
            constant=Value(7),
        )
        .order_by("id")
        .values("id", "double", "label", "constant")
    )
    await assert_parity(
        Product.objects.values("status")
        .annotate(total=Sum("quantity"), n=Count("id"))
        .order_by("status")
    )
    await assert_parity(Product.objects.order_by("-price", "id").values("id", "price")[1:3])
    await assert_parity(Product.objects.values("status").distinct().order_by("status"))


async def test_decimal_aggregates(catalog):
    queryset = (
        Product.objects.values("is_active").annotate(total=Sum("price")).order_by("is_active")
    )
    if IS_POSTGRES:
        # numeric arithmetic is exact, so the engine renders it directly.
        rows = await assert_parity(queryset)
        assert rows == [
            {"is_active": False, "total": "3.00"},
            {"is_active": True, "total": "12.60"},
        ]
    else:
        # SQLite computes decimals as floats and the ORM formats computed values
        # differently from columns; the engine defers to it rather than guess.
        await assert_parity(queryset, expect_native=False)


async def test_model_querysets_drop_sensitive_columns(catalog):
    rows = await assert_parity(Product.objects.order_by("id"))
    assert "api_token" not in rows[0]
    assert set(ALL_COLUMNS) <= set(rows[0])

    only = await assert_parity(Product.objects.only("name", "price").order_by("id"))
    assert set(only[0]) == {"id", "name", "price"}

    deferred = await assert_parity(Product.objects.defer("attributes", "thumbnail").order_by("id"))
    assert "attributes" not in deferred[0]
    assert "thumbnail" not in deferred[0]
    assert "api_token" not in deferred[0]

    # Naming the column in only() is an explicit opt-in.
    explicit = await assert_parity(Product.objects.only("api_token").order_by("id"))
    assert explicit[0]["api_token"] == "tok_secret_1"


async def test_single_row_and_cursor(catalog):
    first = catalog["products"][0]
    row = await assert_parity(Product.objects.filter(pk=first.pk).values("id", "name"), one=True)
    assert row == {"id": first.pk, "name": 'Hammer "Pro"'}

    missing = await fetch_json(Product.objects.filter(pk=0).values("id"), one=True)
    assert (missing.json, missing.rows) == (b"null", 0)

    page = await fetch_json(
        Product.objects.order_by("id").values("id", "name")[:2], cursor_field="id"
    )
    assert page.rows == 2
    assert json.loads(page.cursor) == catalog["products"][1].pk

    with pytest.raises(ValueError, match="cursor_field"):
        await fetch_json(Product.objects.values("id"), cursor_field="name")


async def test_empty_querysets_do_not_touch_the_database(catalog):
    result = await fetch_json(Product.objects.none().values("id"))
    assert (result.json, result.rows) == (b"[]", 0)
    result = await fetch_json(Product.objects.filter(pk__in=[]).values("id"))
    assert (result.json, result.rows) == (b"[]", 0)


async def test_hostile_values_are_bound_not_interpolated(catalog):
    hostile = "x'; DROP TABLE sampleapp_product; --"
    rows = await assert_parity(Product.objects.filter(name=hostile).values("id"))
    assert rows == []
    assert await Product.objects.acount() == 3


async def test_unsupported_shapes_are_rejected_up_front(catalog):
    with pytest.raises(TypeError, match="values"):
        await fetch_json(Product.objects.values_list("id", "name"))
    with pytest.raises(TypeError, match="prefetch_related"):
        await fetch_json(Category.objects.prefetch_related("products"))
    with pytest.raises(TypeError, match="QuerySet"):
        await fetch_json([{"id": 1}])


async def test_fields_with_python_conversions_fall_back_to_the_orm():
    await Vault.objects.acreate(label="a", payload="plain text secret")
    rows = await assert_parity(Vault.objects.values("label", "payload"), expect_native=False)
    # The ORM decoded the stored value; serving the raw column would have leaked
    # the stored representation instead.
    assert rows == [{"label": "a", "payload": "plain text secret"}]

    # Columns without conversions on the same model still use the native path.
    await assert_parity(Vault.objects.values("label"))


async def test_uuid_primary_keys(catalog):
    tickets = [await Ticket.objects.acreate(title=f"t{i}") for i in range(3)]
    rows = await assert_parity(Ticket.objects.order_by("id").values("id", "title"))
    assert [row["id"] for row in rows] == [str(t.id) for t in tickets]
    after = await assert_parity(
        Ticket.objects.filter(id__gt=tickets[0].id).order_by("id").values("id")
    )
    assert len(after) == 2


async def test_disabled_engine_serves_through_the_orm(catalog, settings):
    settings.LIGHTNING = {"NATIVE_ENABLED": False}
    result = await fetch_json(Product.objects.order_by("id").values("id", "name"))
    assert result.native is False
    assert len(json.loads(result.json)) == 3


def test_sync_api_and_transaction_awareness(catalog):
    from django.db import transaction

    result = fetch_json_sync(Product.objects.order_by("id").values("id", "name"))
    assert result.native is True
    assert len(json.loads(result.json)) == 3

    with transaction.atomic():
        Product.objects.filter(pk=catalog["products"][0].pk).update(name="renamed in tx")
        # Inside a transaction the read must observe the uncommitted write, which
        # only the transaction's own connection can.
        inside = fetch_json_sync(Product.objects.order_by("id").values("name")[:1])
        assert inside.native is False
        assert json.loads(inside.json) == [{"name": "renamed in tx"}]


def test_pool_stats_never_expose_credentials(catalog):
    fetch_json_sync(Product.objects.values("id")[:1])
    stats = native.pool_stats()
    assert stats
    assert all(set(entry) == {"backend", "size", "idle", "max_connections"} for entry in stats)
    assert "lightningpass" not in json.dumps(stats)


def test_raw_json_response_passes_bytes_through():
    raw = b'[{"id":1,"username":"bolt"}]'
    response = raw_json_response(raw, headers={"X-Next-Cursor": "1"})
    assert response.to_bytes() is raw
    assert response.media_type == "application/json"
    assert response.headers["X-Next-Cursor"] == "1"


@pytest.mark.parametrize(
    ("name", "sensitive"),
    [
        ("password", True),
        ("key_hash", True),
        ("stripe_secret_key", True),
        ("reset_token", True),
        ("api_key", True),
        ("totp_secret", True),
        ("email", False),
        ("username", False),
        ("created_at", False),
    ],
)
def test_sensitive_field_detection(name, sensitive):
    assert is_sensitive_field(name) is sensitive


def test_safe_field_names_excludes_credentials():
    from app.models import APIKey, User

    assert "password" not in safe_field_names(User)
    assert "email" in safe_field_names(User)
    assert "key_hash" not in safe_field_names(APIKey)
    assert "email" not in safe_field_names(User, exclude=["email"])


@pytest.mark.parametrize(
    ("db", "expected"),
    [
        (
            {"ENGINE": "django.db.backends.sqlite3", "NAME": "/tmp/db.sqlite3"},
            "sqlite:///tmp/db.sqlite3",
        ),
        (
            {"ENGINE": "django.db.backends.sqlite3", "NAME": "/tmp/my db?.sqlite3"},
            "sqlite:///tmp/my%20db%3F.sqlite3",
        ),
        (
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "appdb",
                "USER": "app",
                "PASSWORD": "p@ss/word",
                "HOST": "db.internal",
                "PORT": 5433,
            },
            "postgres://app:p%40ss%2Fword@db.internal:5433/appdb",
        ),
        (
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "appdb",
                "USER": "app",
                "HOST": "db.internal",
                "OPTIONS": {"sslmode": "verify-full", "sslrootcert": "/etc/ssl/ca.pem", "pool": {}},
            },
            "postgres://app@db.internal:5432/appdb?sslmode=verify-full&sslrootcert=%2Fetc%2Fssl%2Fca.pem",
        ),
        (
            {
                "ENGINE": "django.db.backends.postgresql",
                "NAME": "appdb",
                "HOST": "/var/run/postgresql",
            },
            "postgres://localhost:5432/appdb?host=%2Fvar%2Frun%2Fpostgresql",
        ),
        (
            {"ENGINE": "django.db.backends.postgresql", "NAME": "appdb", "HOST": "::1"},
            "postgres://[::1]:5432/appdb",
        ),
    ],
)
def test_database_url_construction(db, expected):
    assert _db_url_from_settings(db) == expected


@pytest.mark.parametrize(
    "db",
    [
        {"ENGINE": "django.db.backends.sqlite3", "NAME": ":memory:"},
        {"ENGINE": "django.db.backends.sqlite3", "NAME": "file:memorydb?mode=memory&cache=shared"},
        {"ENGINE": "django.db.backends.mysql", "NAME": "appdb"},
    ],
)
def test_unsupported_databases_are_reported(db):
    with pytest.raises(native._UnsupportedQueryError):
        _db_url_from_settings(db)


# --------------------------------------------------------------------------- #
# Shapes the engine must hand to the ORM rather than get wrong
# --------------------------------------------------------------------------- #


async def test_distinct_with_ordering_on_an_unselected_column(catalog):
    # Django appends the ORDER BY column to the SELECT list and strips it per row.
    rows = await assert_parity(
        Product.objects.values("category_id").order_by("name").distinct(), expect_native=False
    )
    assert len(rows) == 3
    assert set(rows[0]) == {"category_id"}


async def test_date_lookups_and_truncation(catalog):
    from django.db.models.functions import TruncDate

    # On SQLite these compile to functions Django implements in Python.
    expect_native = IS_POSTGRES
    rows = await assert_parity(
        Product.objects.filter(created_at__date=dt.date(2026, 7, 27)).values("id"),
        expect_native=expect_native,
    )
    assert rows == [{"id": catalog["products"][0].pk}]
    await assert_parity(
        Product.objects.annotate(day=TruncDate("created_at")).order_by("id").values("id", "day"),
        expect_native=expect_native,
    )
    await assert_parity(
        Product.objects.filter(name__regex=r"^Rubber").values("name"), expect_native=expect_native
    )


async def test_json_key_transforms(catalog):
    await Product.objects.filter(pk=catalog["products"][0].pk).aupdate(
        attributes={"label": "plain text", "count": 3, "nested": {"deep": [1, 2]}}
    )
    queryset = Product.objects.order_by("id").values(
        "id", "attributes__label", "attributes__count", "attributes__nested"
    )
    rows = await assert_parity(queryset, expect_native=IS_POSTGRES)
    assert rows[0]["attributes__label"] == "plain text"
    assert rows[0]["attributes__nested"] == {"deep": [1, 2]}
    assert rows[1]["attributes__label"] is None


async def test_more_parameters_than_the_protocol_allows(catalog, monkeypatch):
    monkeypatch.setitem(native._MAX_BIND_PARAMETERS, connection.vendor, 5)
    ids = [p.pk for p in catalog["products"]] + list(range(10_000, 10_010))
    rows = await assert_parity(
        Product.objects.filter(id__in=ids).order_by("id").values("id"), expect_native=False
    )
    assert len(rows) == 3


async def test_small_decimals_use_plain_notation_on_both_paths(catalog):
    from django.db.models import DecimalField, ExpressionWrapper

    tiny = ExpressionWrapper(
        Value(Decimal("0.0000001000")), output_field=DecimalField(max_digits=20, decimal_places=10)
    )
    queryset = Product.objects.annotate(tiny=tiny).order_by("id").values("id", "tiny")[:1]
    native_result = await fetch_json(queryset)
    orm_result = _encode_rows([row async for row in queryset], False, None)
    for result in (native_result, orm_result) if IS_POSTGRES else (orm_result,):
        value = json.loads(result.json)[0]["tiny"]
        assert "E" not in value.upper(), value
        assert Decimal(value) == Decimal("0.0000001")


@pytest.mark.skipif(IS_POSTGRES, reason="SQLite does not enforce column types")
async def test_malformed_datetime_text_falls_back_instead_of_crashing(catalog):
    from asgiref.sync import sync_to_async

    def corrupt():
        with connection.cursor() as cursor:
            cursor.execute(
                "UPDATE sampleapp_product SET created_at = %s WHERE id = %s",
                ["2026-07-27 12:00:0\u00e9", catalog["products"][0].pk],
            )

    await sync_to_async(corrupt)()
    queryset = Product.objects.order_by("id").values("id", "created_at")
    # The process survives, and the answer is whatever the ORM makes of the data.
    rows = await assert_parity(queryset, expect_native=False)
    assert rows[0]["created_at"] is None
    assert rows[1]["created_at"] == "2026-07-28T08:30:00.250000Z"


async def test_naive_datetimes_on_postgres_are_left_to_the_orm(catalog, settings):
    if not IS_POSTGRES:
        pytest.skip("only PostgreSQL has a session time zone")
    settings.USE_TZ = False
    result = await fetch_json(Product.objects.order_by("id").values("id")[:1])
    assert result.native is False


def test_server_side_timeout_follows_the_client_deadline(monkeypatch, settings):
    calls = []

    class Recorder:
        @staticmethod
        def configure_pool(url, **kwargs):
            calls.append(kwargs)

    monkeypatch.setattr(native, "_native", Recorder)
    monkeypatch.setattr(native, "_configured_urls", set())

    settings.LIGHTNING = {"NATIVE_QUERY_TIMEOUT_MS": 4_000}
    native._ensure_pool_configured("postgres://a")
    assert calls[-1]["statement_timeout_ms"] == 5_000

    # Behind a transaction-mode pooler startup options are rejected: no server timeout.
    settings.LIGHTNING = {"NATIVE_PREPARED_STATEMENTS": False}
    native._ensure_pool_configured("postgres://b")
    assert calls[-1]["statement_timeout_ms"] is None
    assert calls[-1]["statement_cache_capacity"] == 0

    settings.LIGHTNING = {"NATIVE_STATEMENT_TIMEOUT_MS": 750}
    native._ensure_pool_configured("postgres://c")
    assert calls[-1]["statement_timeout_ms"] == 750

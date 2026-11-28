"""Benchmark endpoints: the same rows and JSON shape through three code paths.

- ``/bench/drf/items``     Django REST Framework view, served through the Django
                           fallback mount (what an unported endpoint costs)
- ``/bench/orm/items``     django-bolt handler, ORM ``.values()`` + msgspec
- ``/bench/native/items``  django-bolt handler, django-lightning native engine

``/bench/plaintext`` measures the server with no database work at all.
"""

from django_bolt import BoltAPI
from django_bolt.exceptions import HTTPException

from benchmarks.models import BenchItem
from django_lightning.native import native_json_response, native_object_response

FIELDS = (
    "id",
    "sku",
    "name",
    "description",
    "category",
    "price",
    "quantity",
    "rating",
    "is_active",
    "created_at",
    "updated_at",
)

api = BoltAPI(enable_logging=False, validate_response=False)


def _page(limit: int):
    limit = max(1, min(limit, 1000))
    return BenchItem.objects.filter(is_active=True).order_by("id").values(*FIELDS)[:limit]


@api.get("/bench/plaintext")
async def plaintext():
    return {"message": "Hello, World!"}


@api.get("/bench/orm/items")
async def orm_items(limit: int = 100):
    return [row async for row in _page(limit)]


@api.get("/bench/native/items")
async def native_items(limit: int = 100):
    return await native_json_response(_page(limit))


@api.get("/bench/orm/items/{item_id}")
async def orm_item(item_id: int):
    row = await BenchItem.objects.filter(pk=item_id).values(*FIELDS).afirst()
    if row is None:
        raise HTTPException(404, "Not found")
    return row


@api.get("/bench/native/items/{item_id}")
async def native_item(item_id: int):
    return await native_object_response(BenchItem.objects.filter(pk=item_id).values(*FIELDS))


# Unported endpoints fall through to the Django URLconf (the DRF baseline).
api.mount_django("/")

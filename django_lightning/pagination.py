"""Keyset iteration helpers for processing large tables with flat memory use."""

from collections.abc import AsyncGenerator, Sequence
from typing import Any

from django.db.models import Model, QuerySet


async def akeyset_chunker[T: Model](
    queryset: QuerySet[T],
    chunk_size: int = 2000,
    pk_field: str = "id",
    use_values: bool = True,
    fields: Sequence[str] | None = None,
) -> AsyncGenerator[list[dict[str, Any]] | list[T], None]:
    """Yield chunks of a queryset using keyset pagination on ``pk_field``.

    Each chunk is fetched with ``WHERE pk > last_seen ORDER BY pk LIMIT n``, so the
    cost per chunk stays constant however deep into the table the iteration is
    (unlike ``OFFSET``), and no server-side cursor is held open, which keeps it
    safe behind PgBouncer in transaction mode.

    Args:
        queryset: Base queryset. Any existing ordering is replaced.
        chunk_size: Rows per chunk.
        pk_field: Unique, indexed, monotonically comparable column to page on.
        use_values: Yield plain dicts instead of model instances (much less memory).
        fields: Columns to select when ``use_values`` is true (default: all).
            ``pk_field`` is always included.

    Yields:
        Lists of dicts (``use_values=True``) or model instances.
    """
    if chunk_size <= 0:
        raise ValueError("chunk_size must be a positive integer")

    base_qs: Any = queryset.order_by(pk_field)
    if use_values:
        if fields:
            selected = list(dict.fromkeys([*fields, pk_field]))
            base_qs = base_qs.values(*selected)
        else:
            base_qs = base_qs.values()

    greater_than = f"{pk_field}__gt"
    last_pk: Any = None

    while True:
        chunk_qs = base_qs if last_pk is None else base_qs.filter(**{greater_than: last_pk})
        items = [item async for item in chunk_qs[:chunk_size]]
        if not items:
            return

        yield items

        if len(items) < chunk_size:
            return
        last_item = items[-1]
        last_pk = (
            last_item[pk_field] if isinstance(last_item, dict) else getattr(last_item, pk_field)
        )

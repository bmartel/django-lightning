"""Response caching for async handlers on top of Django's cache framework."""

from __future__ import annotations

import asyncio
import functools
import hashlib
import logging
from collections.abc import Callable, Sequence
from typing import Any

import msgspec
from django.core.cache import cache
from django.db import models
from django_bolt import Response
from django_bolt.request import is_request

logger = logging.getLogger("django_lightning.cache")

# In-flight computations per (event loop, cache key), so concurrent misses for the
# same key run the handler once instead of stampeding the database. A future
# belongs to the loop that created it and cannot be awaited from another one, and
# the server may run one loop per worker thread, hence the loop in the key.
_inflight: dict[tuple[int, str], asyncio.Future[Any]] = {}


def _stable(value: Any) -> Any:
    """Reduce a value to something whose encoding is the same on every call."""
    if isinstance(value, models.Model):
        return f"{value._meta.label_lower}:{value.pk}"
    if isinstance(value, dict):
        return {str(k): _stable(v) for k, v in sorted(value.items(), key=lambda kv: str(kv[0]))}
    if isinstance(value, list | tuple):
        return [_stable(v) for v in value]
    if isinstance(value, set | frozenset):
        return sorted(str(v) for v in value)
    return value


def _fingerprint(value: Any) -> bytes:
    try:
        return msgspec.json.encode(_stable(value))
    except (TypeError, msgspec.EncodeError):
        # Objects msgspec cannot encode: fall back to their type and repr. A repr
        # that embeds a memory address only costs cache hits, never correctness.
        return f"{type(value).__qualname__}:{value!r}".encode()


# Headers that carry a credential. When the framework has not resolved a user for
# the request (API keys, session cookies, custom schemes), the credential itself
# identifies the caller.
_CREDENTIAL_HEADERS = ("authorization", "x-api-key", "cookie")


def _request_identity(request: Any) -> str:
    """Who is asking, so one caller's cached response is never served to another."""
    context = getattr(request, "context", None)
    if isinstance(context, dict):
        user_id = context.get("user_id")
        if user_id:
            return f"user:{user_id}"
    headers = request.headers
    presented = [(name, headers.get(name)) for name in _CREDENTIAL_HEADERS]
    if any(value for _, value in presented):
        # Only a digest goes into the key: cache keys end up in logs and tooling.
        digest = hashlib.sha256(_fingerprint(presented)).hexdigest()[:24]
        return f"cred:{digest}"
    return "anonymous"


def generate_cache_key(
    prefix: str,
    func_name: str,
    args: tuple,
    kwargs: dict[str, Any],
    *,
    vary_on_user: bool = True,
    vary_headers: Sequence[str] = (),
) -> str:
    """Build a cache key from the handler name, request and call arguments.

    The request contributes its method, path, sorted query string, the caller's
    identity (unless ``vary_on_user`` is false) and the values of ``vary_headers``.
    Every other argument is hashed, including injected dependencies such as the
    current user.

    The caller's identity is the authenticated user when the framework resolved
    one, otherwise a digest of the credentials presented (``Authorization``,
    ``X-API-Key``, cookies). Anything else a handler reads from the request to
    decide what to return, such as a tenant header, must be listed in
    ``vary_headers``.
    """
    key_parts = [prefix, func_name]

    request = next((a for a in (*args, *kwargs.values()) if is_request(a)), None)
    if request is not None:
        key_parts.append(request.method)
        key_parts.append(request.path)
        query = request.query
        if query:
            key_parts.append(hashlib.sha256(_fingerprint(dict(query))).hexdigest()[:16])
        if vary_on_user:
            key_parts.append(_request_identity(request))
        if vary_headers:
            headers = request.headers
            chosen = [(name.lower(), headers.get(name.lower())) for name in vary_headers]
            key_parts.append(hashlib.sha256(_fingerprint(chosen)).hexdigest()[:16])

    plain_args = [a for a in args if not is_request(a)]
    plain_kwargs = {k: v for k, v in kwargs.items() if not is_request(v)}
    if plain_args or plain_kwargs:
        digest = hashlib.sha256(_fingerprint([plain_args, plain_kwargs])).hexdigest()[:16]
        key_parts.append(digest)

    # Cache backends restrict key characters and length (memcached: 250 bytes, no
    # whitespace or control characters); hash the variable part when it is unsafe.
    key = ":".join(key_parts)
    if len(key) > 200 or not key.isascii() or any(ch <= " " or ch == "\x7f" for ch in key):
        readable = "".join(ch for ch in prefix if ch.isascii() and (ch.isalnum() or ch in "_-."))
        return f"{readable[:40]}:{hashlib.sha256(key.encode()).hexdigest()}"
    return key


def cache_response(
    ttl: int = 60,
    key_prefix: str = "bolt_cache",
    key_builder: Callable[..., str] | None = None,
    *,
    vary_on_user: bool = True,
    vary_headers: Sequence[str] = (),
    raw: bool = False,
):
    """Cache the JSON-serializable result of an async handler.

    Results are stored as msgspec-encoded JSON bytes. Concurrent requests that
    miss the same key share one execution of the handler. A cache backend outage
    degrades to calling the handler directly; it never fails the request.

    Args:
        ttl: Time to live in seconds.
        key_prefix: Namespace for the generated keys.
        key_builder: Optional ``(*args, **kwargs) -> str`` replacing key generation.
            When you supply one you are responsible for including the user identity
            if the response is user-specific.
        vary_on_user: Include the caller's identity in generated keys (default on).
            Turn off only for responses that are identical for every caller.
        vary_headers: Request headers whose values change the response (for
            example ``("X-Tenant-Slug",)``); each distinct combination is cached
            separately.
        raw: Return the cached bytes as a ready-made JSON ``Response`` so a hit
            skips decoding and re-encoding entirely. The handler result must then
            be JSON-serializable; response-model validation is bypassed on hits.

    Usage::

        @api.get("/api/products")
        @cache_response(ttl=300, key_prefix="products", vary_on_user=False, raw=True)
        async def list_products():
            return [...]
    """

    def decorator(func: Callable):
        name = f"{func.__module__}.{func.__qualname__}"

        def finish(encoded: bytes) -> Any:
            return Response(encoded) if raw else msgspec.json.decode(encoded)

        @functools.wraps(func)
        async def wrapper(*args, **kwargs):
            if key_builder is not None:
                cache_key = key_builder(*args, **kwargs)
            else:
                cache_key = generate_cache_key(
                    key_prefix,
                    name,
                    args,
                    kwargs,
                    vary_on_user=vary_on_user,
                    vary_headers=vary_headers,
                )

            try:
                cached = await cache.aget(cache_key)
            except Exception:
                logger.warning(
                    "Cache read failed for %s; calling the handler.", cache_key, exc_info=True
                )
                cached = None
            if isinstance(cached, bytes):
                return finish(cached)

            loop = asyncio.get_running_loop()
            flight = (id(loop), cache_key)
            pending = _inflight.get(flight)
            if pending is not None:
                encoded = await asyncio.shield(pending)
                return finish(encoded) if encoded is not None else await func(*args, **kwargs)

            future: asyncio.Future[Any] = loop.create_future()
            _inflight[flight] = future
            try:
                result = await func(*args, **kwargs)
                try:
                    encoded = msgspec.json.encode(result)
                except (TypeError, msgspec.EncodeError):
                    # Not JSON-serializable (a streaming response, for example):
                    # nothing to cache, and waiters must compute their own result.
                    future.set_result(None)
                    return result
                future.set_result(encoded)
                try:
                    await cache.aset(cache_key, encoded, timeout=ttl)
                except Exception:
                    logger.warning("Cache write failed for %s.", cache_key, exc_info=True)
                return Response(encoded) if raw else result
            except asyncio.CancelledError:
                # Only this request was cancelled; waiters compute their own result.
                if not future.done():
                    future.set_result(None)
                raise
            except Exception as exc:
                if not future.done():
                    future.set_exception(exc)
                    # Mark as retrieved so an unawaited failure is not logged twice.
                    future.exception()
                raise
            finally:
                _inflight.pop(flight, None)

        return wrapper

    return decorator


async def ainvalidate_cache_key(cache_key: str) -> bool:
    """Delete a cache key. Returns ``False`` if the cache backend was unreachable."""
    try:
        await cache.adelete(cache_key)
        return True
    except Exception:
        logger.warning("Cache invalidation failed for %s.", cache_key, exc_info=True)
        return False

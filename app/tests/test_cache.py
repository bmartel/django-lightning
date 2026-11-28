import pytest

from django_lightning.cache import ainvalidate_cache_key, cache_response, generate_cache_key


@pytest.mark.asyncio
async def test_generate_cache_key():
    key1 = generate_cache_key("test", "my_func", (), {"a": 1, "b": "hello"})
    key2 = generate_cache_key("test", "my_func", (), {"b": "hello", "a": 1})
    assert key1 == key2
    assert key1.startswith("test:my_func:")


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_cache_response_decorator():
    call_count = 0

    @cache_response(ttl=60, key_prefix="test_counter")
    async def get_data(category_id: int):
        nonlocal call_count
        call_count += 1
        return {"category_id": category_id, "count": call_count}

    # First call: cache miss
    res1 = await get_data(category_id=42)
    assert res1 == {"category_id": 42, "count": 1}
    assert call_count == 1

    # Second call with same parameter: cache hit!
    res2 = await get_data(category_id=42)
    assert res2 == {"category_id": 42, "count": 1}
    assert call_count == 1  # Function not executed again

    # Call with different parameter: cache miss
    res3 = await get_data(category_id=99)
    assert res3 == {"category_id": 99, "count": 2}
    assert call_count == 2


@pytest.mark.django_db
@pytest.mark.asyncio
async def test_cache_invalidation():
    custom_key = "custom_product_key_123"

    @cache_response(ttl=300, key_builder=lambda id: f"custom_product_key_{id}")
    async def fetch_product(id: int):
        return {"id": id, "name": "Lightning Widget"}

    # Populate cache
    val1 = await fetch_product(123)
    assert val1["name"] == "Lightning Widget"

    # Invalidate cache
    success = await ainvalidate_cache_key(custom_key)
    assert success is True


@pytest.mark.django_db
async def test_concurrent_misses_share_one_execution():
    """A burst of identical requests must not stampede the handler."""
    import asyncio

    calls = 0

    @cache_response(ttl=60, key_prefix="stampede")
    async def slow(item_id: int):
        nonlocal calls
        calls += 1
        await asyncio.sleep(0.05)
        return {"item_id": item_id, "calls": calls}

    results = await asyncio.gather(*(slow(item_id=7) for _ in range(25)))
    assert calls == 1
    assert all(result == {"item_id": 7, "calls": 1} for result in results)


@pytest.mark.django_db
async def test_failures_are_not_cached_and_reach_every_waiter():
    attempts = 0

    @cache_response(ttl=60, key_prefix="failing")
    async def flaky():
        nonlocal attempts
        attempts += 1
        if attempts == 1:
            raise RuntimeError("upstream down")
        return {"ok": True}

    with pytest.raises(RuntimeError, match="upstream down"):
        await flaky()
    # The error was not cached: the next call runs the handler again and succeeds.
    assert await flaky() == {"ok": True}
    assert attempts == 2


@pytest.mark.django_db
async def test_raw_mode_returns_ready_made_responses():
    from django_bolt import Response

    @cache_response(ttl=60, key_prefix="rawmode", raw=True)
    async def listing():
        return [{"id": 1}]

    miss = await listing()
    hit = await listing()
    assert isinstance(miss, Response)
    assert isinstance(hit, Response)
    assert miss.to_bytes() == hit.to_bytes() == b'[{"id":1}]'


@pytest.mark.django_db
async def test_unserializable_results_pass_through_uncached():
    calls = 0
    sentinel = object()

    @cache_response(ttl=60, key_prefix="unserializable")
    async def streaming():
        nonlocal calls
        calls += 1
        return sentinel

    assert await streaming() is sentinel
    assert await streaming() is sentinel
    assert calls == 2


@pytest.mark.django_db
async def test_cache_backend_outage_degrades_to_calling_the_handler(monkeypatch):
    from django_lightning import cache as cache_module

    class Broken:
        async def aget(self, *args, **kwargs):
            raise ConnectionError("cache down")

        async def aset(self, *args, **kwargs):
            raise ConnectionError("cache down")

        async def adelete(self, *args, **kwargs):
            raise ConnectionError("cache down")

    monkeypatch.setattr(cache_module, "cache", Broken())

    @cache_response(ttl=60, key_prefix="outage")
    async def handler():
        return {"served": True}

    assert await handler() == {"served": True}
    assert await ainvalidate_cache_key("anything") is False


def test_cache_keys_are_stable_and_backend_safe():
    from app.models import User

    user = User(pk=42, username="alice")
    same_user = User(pk=42, username="renamed")
    other_user = User(pk=43, username="alice")

    key = generate_cache_key("p", "f", (), {"user": user, "filters": {"b": 1, "a": 2}})
    # Keyed on identity (pk), independent of dict ordering and of mutable attributes.
    assert key == generate_cache_key("p", "f", (), {"filters": {"a": 2, "b": 1}, "user": same_user})
    assert key != generate_cache_key(
        "p", "f", (), {"user": other_user, "filters": {"b": 1, "a": 2}}
    )

    hostile = generate_cache_key("p", "f with spaces\nand newline", ("x" * 500,), {})
    assert len(hostile) <= 250
    assert not any(ch.isspace() for ch in hostile)


class _FakeRequest:
    """Stands in for the server's request object in key-generation tests."""

    method = "GET"
    path = "/reports"
    query: dict = {}

    def __init__(self, headers=None, context=None):
        self.headers = headers or {}
        self.context = context


@pytest.fixture
def fake_requests(monkeypatch):
    from django_lightning import cache as cache_module

    monkeypatch.setattr(cache_module, "is_request", lambda value: isinstance(value, _FakeRequest))
    return _FakeRequest


def _key(request, **options):
    return generate_cache_key("p", "handler", (request,), {}, **options)


def test_callers_with_different_credentials_never_share_an_entry(fake_requests):
    jwt_user_8 = _key(fake_requests(context={"user_id": "8"}))
    jwt_user_9 = _key(fake_requests(context={"user_id": "9"}))
    api_key_a = _key(fake_requests(headers={"x-api-key": "bolt_aaaaaaaaaaaaaaaa"}))
    api_key_b = _key(fake_requests(headers={"x-api-key": "bolt_bbbbbbbbbbbbbbbb"}))
    session_a = _key(fake_requests(headers={"cookie": "sessionid=aaa"}))
    session_b = _key(fake_requests(headers={"cookie": "sessionid=bbb"}))
    anonymous = _key(fake_requests())

    keys = [jwt_user_8, jwt_user_9, api_key_a, api_key_b, session_a, session_b, anonymous]
    assert len(set(keys)) == len(keys)
    # Same credential, same entry.
    assert api_key_a == _key(fake_requests(headers={"x-api-key": "bolt_aaaaaaaaaaaaaaaa"}))
    # Credentials never appear in a cache key.
    assert "bolt_aaaa" not in api_key_a
    assert "sessionid" not in session_a

    # Only an explicit opt-out makes a response shared between callers.
    assert _key(fake_requests(headers={"x-api-key": "k1"}), vary_on_user=False) == _key(
        fake_requests(headers={"x-api-key": "k2"}), vary_on_user=False
    )


def test_vary_headers_separate_entries_per_header_value(fake_requests):
    tenant_one = fake_requests(headers={"x-tenant-slug": "one"}, context={"user_id": "8"})
    tenant_two = fake_requests(headers={"x-tenant-slug": "two"}, context={"user_id": "8"})
    # Without being told, the key cannot know the handler reads this header...
    assert _key(tenant_one) == _key(tenant_two)
    # ...so handlers that do must declare it.
    assert _key(tenant_one, vary_headers=["X-Tenant-Slug"]) != _key(
        tenant_two, vary_headers=["X-Tenant-Slug"]
    )
    assert _key(tenant_one, vary_headers=["X-Tenant-Slug"]) == _key(
        fake_requests(headers={"x-tenant-slug": "one"}, context={"user_id": "8"}),
        vary_headers=["x-tenant-slug"],
    )


@pytest.mark.django_db
def test_single_flight_does_not_share_futures_across_event_loops():
    """The server may run one event loop per worker thread."""
    import asyncio
    import threading

    started = threading.Barrier(3)
    results, errors = [], []

    @cache_response(ttl=60, key_prefix="multi_loop")
    async def handler():
        await asyncio.sleep(0.2)
        return {"ok": True}

    def run_in_own_loop():
        async def call():
            started.wait(timeout=5)
            return await handler()

        try:
            results.append(asyncio.run(call()))
        except Exception as exc:  # noqa: BLE001 - the test reports any failure
            errors.append(exc)

    threads = [threading.Thread(target=run_in_own_loop) for _ in range(3)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join(timeout=10)

    assert errors == []
    assert results == [{"ok": True}] * 3

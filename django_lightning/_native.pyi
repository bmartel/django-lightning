"""Type stubs for the compiled extension (source: rust_core/crates/rust_core_pyo3)."""

from collections.abc import Awaitable, Iterable, Sequence
from typing import Any

class NativeError(Exception): ...
class NativeUnsupportedError(NativeError): ...
class NativeDatabaseError(NativeError): ...
class NativePoolError(NativeError): ...
class NativeDecodeError(NativeError): ...
class NativeTimeoutError(NativeError): ...

_Column = tuple[str, str, int | None]
_Fetched = tuple[bytes, int, bytes | None]

def version() -> str: ...
def fetch(
    url: str,
    sql: str,
    params: Iterable[Any],
    columns: Sequence[_Column],
    *,
    one: bool = False,
    cursor_column: int | None = None,
    utc: bool = True,
    persistent: bool = True,
    timeout_ms: int | None = None,
) -> Awaitable[_Fetched]: ...
def fetch_blocking(
    url: str,
    sql: str,
    params: Iterable[Any],
    columns: Sequence[_Column],
    *,
    one: bool = False,
    cursor_column: int | None = None,
    utc: bool = True,
    persistent: bool = True,
    timeout_ms: int | None = None,
) -> _Fetched: ...
def configure_pool(
    url: str,
    *,
    max_connections: int | None = None,
    min_connections: int | None = None,
    acquire_timeout_ms: int | None = None,
    idle_timeout_ms: int | None = None,
    max_lifetime_ms: int | None = None,
    statement_timeout_ms: int | None = None,
    statement_cache_capacity: int | None = None,
    application_name: str | None = None,
) -> bool: ...
def pool_stats() -> list[dict[str, Any]]: ...
def close_pools() -> None: ...
def process_raw_bytes(input_bytes: bytes) -> bytes: ...

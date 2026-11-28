//! PyO3 bindings for `django_lightning._native`.
//!
//! This crate only translates between Python objects and the engine's types; the
//! work happens in the workspace crates (`db_engine`, `core_utils`).

use std::sync::OnceLock;
use std::time::Duration;

use db_engine::{Column, EngineError, Kind, Param, PoolConfig, QueryOutput, QuerySpec, Shape};
use pyo3::create_exception;
use pyo3::exceptions::{PyException, PyValueError};
use pyo3::prelude::*;
use pyo3::types::{PyBool, PyBytes, PyDict, PyFloat, PyInt, PyString, PyTuple};

create_exception!(
    _native,
    NativeError,
    PyException,
    "Base class for native engine errors."
);
create_exception!(
    _native,
    NativeUnsupportedError,
    NativeError,
    "The query cannot be served natively; run it through the ORM instead."
);
create_exception!(
    _native,
    NativeDatabaseError,
    NativeError,
    "The database rejected the query. args = (message, sqlstate_or_None)."
);
create_exception!(
    _native,
    NativePoolError,
    NativeError,
    "Connecting or acquiring a connection failed."
);
create_exception!(
    _native,
    NativeDecodeError,
    NativeError,
    "A result value could not be rendered as JSON."
);
create_exception!(
    _native,
    NativeTimeoutError,
    NativeError,
    "The query exceeded its deadline."
);

fn to_py_err(err: EngineError) -> PyErr {
    match err {
        EngineError::Unsupported(_) => NativeUnsupportedError::new_err(err.to_string()),
        EngineError::Database { message, code } => NativeDatabaseError::new_err((message, code)),
        EngineError::Pool(_) => NativePoolError::new_err(err.to_string()),
        EngineError::Decode(_) => NativeDecodeError::new_err(err.to_string()),
        EngineError::Timeout(_) => NativeTimeoutError::new_err(err.to_string()),
    }
}

fn unsupported(message: impl Into<String>) -> PyErr {
    to_py_err(EngineError::unsupported(message))
}

/// The Tokio runtime and its connection pools do not survive `fork()`: worker
/// threads exist only in the parent. If this module was first used in a parent
/// process, refuse in the child so the caller falls back to the ORM path instead
/// of hanging on a runtime with no threads.
fn ensure_runtime_owner() -> PyResult<()> {
    static OWNER: OnceLock<u32> = OnceLock::new();
    let pid = std::process::id();
    if *OWNER.get_or_init(|| pid) == pid {
        Ok(())
    } else {
        Err(unsupported(
            "the native runtime was started before this process was forked; \
             run the first native query after the fork",
        ))
    }
}

fn tagged_param(tag: &str, value: &Bound<'_, PyAny>) -> PyResult<Param> {
    Ok(match tag {
        "tstz" => Param::TimestampTz(value.extract()?),
        "ts" => Param::Timestamp(value.extract()?),
        "date" => Param::Date(value.extract()?),
        "time" => Param::Time(value.extract()?),
        "uuid" => {
            let bytes = value.cast::<PyBytes>()?.as_bytes();
            let bytes: [u8; 16] = bytes
                .try_into()
                .map_err(|_| unsupported("uuid parameter must be 16 bytes"))?;
            Param::Uuid(bytes)
        }
        "num" => Param::Numeric(value.extract()?),
        "json" => Param::Json(value.extract()?),
        "ints" => Param::IntArray(value.extract()?),
        "strs" => Param::TextArray(value.extract()?),
        other => return Err(unsupported(format!("unknown parameter tag '{other}'"))),
    })
}

fn extract_param(obj: &Bound<'_, PyAny>) -> PyResult<Param> {
    if obj.is_none() {
        return Ok(Param::Null);
    }
    // `bool` is a subclass of `int`, so it has to be checked first.
    if let Ok(value) = obj.cast_exact::<PyBool>() {
        return Ok(Param::Bool(value.is_true()));
    }
    if obj.is_instance_of::<PyInt>() {
        return obj
            .extract::<i64>()
            .map(Param::Int)
            .map_err(|_| unsupported("integer parameter does not fit in 64 bits"));
    }
    if obj.is_instance_of::<PyFloat>() {
        return Ok(Param::Float(obj.extract()?));
    }
    if obj.is_instance_of::<PyString>() {
        return Ok(Param::Text(obj.extract()?));
    }
    if let Ok(bytes) = obj.cast::<PyBytes>() {
        return Ok(Param::Bytes(bytes.as_bytes().to_vec()));
    }
    if let Ok(tuple) = obj.cast::<PyTuple>()
        && tuple.len() == 2
    {
        let tag: String = tuple.get_item(0)?.extract()?;
        return tagged_param(&tag, &tuple.get_item(1)?);
    }
    Err(unsupported(format!(
        "parameter of type {}",
        obj.get_type()
            .name()
            .map(|n| n.to_string())
            .unwrap_or_else(|_| "<unknown>".into())
    )))
}

#[allow(clippy::too_many_arguments)]
fn build_spec(
    sql: String,
    params: &Bound<'_, PyAny>,
    columns: Vec<(String, String, Option<u8>)>,
    one: bool,
    cursor_column: Option<usize>,
    utc: bool,
    persistent: bool,
    timeout_ms: Option<u64>,
) -> PyResult<QuerySpec> {
    let params = params
        .try_iter()?
        .map(|item| extract_param(&item?))
        .collect::<PyResult<Vec<Param>>>()?;
    let columns = columns
        .iter()
        .map(|(name, kind, scale)| {
            Ok(Column::new(
                name,
                Kind::parse(kind, *scale).map_err(to_py_err)?,
            ))
        })
        .collect::<PyResult<Vec<Column>>>()?;
    if cursor_column.is_some_and(|index| index >= columns.len()) {
        return Err(PyValueError::new_err("cursor_column is out of range"));
    }
    Ok(QuerySpec {
        sql,
        params,
        columns,
        shape: if one { Shape::One } else { Shape::Many },
        cursor_column,
        utc,
        persistent,
        timeout: timeout_ms.filter(|ms| *ms > 0).map(Duration::from_millis),
    })
}

/// Result of a fetch, converted to `(json: bytes, rows: int, cursor: bytes | None)`.
struct Fetched(QueryOutput);

impl<'py> IntoPyObject<'py> for Fetched {
    type Target = PyTuple;
    type Output = Bound<'py, PyTuple>;
    type Error = PyErr;

    fn into_pyobject(self, py: Python<'py>) -> Result<Self::Output, Self::Error> {
        let json = PyBytes::new(py, &self.0.json);
        let cursor = self
            .0
            .cursor
            .as_deref()
            .map(|cursor| PyBytes::new(py, cursor));
        (json, self.0.rows, cursor).into_pyobject(py)
    }
}

async fn run(url: String, spec: QuerySpec) -> PyResult<Fetched> {
    // Run the query as its own task so that a panic anywhere in the engine is
    // contained by the runtime and comes back here as a join error. It is then
    // reported as a decode error, which the Python layer answers by serving the
    // same queryset through the ORM.
    let task = tokio::spawn(async move {
        let pool = db_engine::get_pool(&url)?;
        db_engine::execute(&pool, &spec).await
    });
    match task.await {
        Ok(result) => result.map(Fetched).map_err(to_py_err),
        Err(join_error) => Err(to_py_err(EngineError::decode(format!(
            "the native engine failed unexpectedly ({join_error})"
        )))),
    }
}

/// Version of the compiled native extension.
#[pyfunction]
fn version() -> &'static str {
    env!("CARGO_PKG_VERSION")
}

/// Execute a query and return an awaitable resolving to
/// `(json: bytes, rows: int, cursor: bytes | None)`.
///
/// The query runs on the extension's own Tokio runtime and connection pool. No
/// Python thread is occupied and the GIL is not held while waiting on the
/// database; the awaitable is resolved on the calling event loop.
#[pyfunction]
#[pyo3(signature = (url, sql, params, columns, *, one=false, cursor_column=None, utc=true, persistent=true, timeout_ms=None))]
#[allow(clippy::too_many_arguments)]
fn fetch<'py>(
    py: Python<'py>,
    url: String,
    sql: String,
    params: &Bound<'py, PyAny>,
    columns: Vec<(String, String, Option<u8>)>,
    one: bool,
    cursor_column: Option<usize>,
    utc: bool,
    persistent: bool,
    timeout_ms: Option<u64>,
) -> PyResult<Bound<'py, PyAny>> {
    ensure_runtime_owner()?;
    let spec = build_spec(
        sql,
        params,
        columns,
        one,
        cursor_column,
        utc,
        persistent,
        timeout_ms,
    )?;
    pyo3_async_runtimes::tokio::future_into_py(py, run(url, spec))
}

/// Blocking variant of [`fetch`] for synchronous code. Releases the GIL while
/// the query runs. Do not call it from inside a running event loop.
#[pyfunction]
#[pyo3(signature = (url, sql, params, columns, *, one=false, cursor_column=None, utc=true, persistent=true, timeout_ms=None))]
#[allow(clippy::too_many_arguments)]
fn fetch_blocking(
    py: Python<'_>,
    url: String,
    sql: String,
    params: &Bound<'_, PyAny>,
    columns: Vec<(String, String, Option<u8>)>,
    one: bool,
    cursor_column: Option<usize>,
    utc: bool,
    persistent: bool,
    timeout_ms: Option<u64>,
) -> PyResult<Fetched> {
    ensure_runtime_owner()?;
    let spec = build_spec(
        sql,
        params,
        columns,
        one,
        cursor_column,
        utc,
        persistent,
        timeout_ms,
    )?;
    py.detach(|| pyo3_async_runtimes::tokio::get_runtime().block_on(run(url, spec)))
}

/// Set pool options for a database URL. Must be called before the first query on
/// that URL; returns `False` if the pool already exists and was left unchanged.
#[pyfunction]
#[pyo3(signature = (url, *, max_connections=None, min_connections=None, acquire_timeout_ms=None, idle_timeout_ms=None, max_lifetime_ms=None, statement_timeout_ms=None, statement_cache_capacity=None, application_name=None))]
#[allow(clippy::too_many_arguments)]
fn configure_pool(
    url: &str,
    max_connections: Option<u32>,
    min_connections: Option<u32>,
    acquire_timeout_ms: Option<u64>,
    idle_timeout_ms: Option<u64>,
    max_lifetime_ms: Option<u64>,
    statement_timeout_ms: Option<u64>,
    statement_cache_capacity: Option<usize>,
    application_name: Option<String>,
) -> PyResult<bool> {
    let mut config = PoolConfig::default();
    if let Some(max) = max_connections {
        if max == 0 {
            return Err(PyValueError::new_err("max_connections must be at least 1"));
        }
        config.max_connections = max;
    }
    if let Some(min) = min_connections {
        config.min_connections = min.min(config.max_connections);
    }
    if let Some(ms) = acquire_timeout_ms {
        config.acquire_timeout = Duration::from_millis(ms.max(1));
    }
    // For the optional lifetimes, 0 means "disabled".
    let optional = |ms: u64| (ms > 0).then(|| Duration::from_millis(ms));
    if let Some(ms) = idle_timeout_ms {
        config.idle_timeout = optional(ms);
    }
    if let Some(ms) = max_lifetime_ms {
        config.max_lifetime = optional(ms);
    }
    if let Some(ms) = statement_timeout_ms {
        config.statement_timeout = optional(ms);
    }
    if let Some(capacity) = statement_cache_capacity {
        config.statement_cache_capacity = capacity;
    }
    if let Some(name) = application_name {
        config.application_name = name;
    }
    db_engine::configure(url, config).map_err(to_py_err)
}

/// Occupancy of every live pool as a list of dicts. Connection URLs are never
/// included because they contain credentials.
#[pyfunction]
fn pool_stats(py: Python<'_>) -> PyResult<Vec<Bound<'_, PyDict>>> {
    db_engine::pool_stats()
        .map_err(to_py_err)?
        .into_iter()
        .map(|stats| {
            let entry = PyDict::new(py);
            entry.set_item("backend", stats.backend.as_str())?;
            entry.set_item("size", stats.size)?;
            entry.set_item("idle", stats.idle)?;
            entry.set_item("max_connections", stats.max_connections)?;
            Ok(entry)
        })
        .collect()
}

/// Close every pool. Later queries reopen them on demand.
#[pyfunction]
fn close_pools(py: Python<'_>) -> PyResult<()> {
    ensure_runtime_owner()?;
    py.detach(|| pyo3_async_runtimes::tokio::get_runtime().block_on(db_engine::close_all()))
        .map_err(to_py_err)
}

/// Round-trip a byte buffer through Rust with the GIL released (FFI example).
#[pyfunction]
fn process_raw_bytes<'py>(py: Python<'py>, input_bytes: &[u8]) -> Bound<'py, PyBytes> {
    let output = py.detach(|| core_utils::process_raw_bytes_impl(input_bytes));
    PyBytes::new(py, &output)
}

fn runtime_threads() -> usize {
    // Database I/O is multiplexed, so a handful of threads serves thousands of
    // concurrent queries; more would only compete with the Python workers.
    std::env::var("LIGHTNING_NATIVE_THREADS")
        .ok()
        .and_then(|value| value.parse::<usize>().ok())
        .filter(|threads| (1..=64).contains(threads))
        .unwrap_or_else(|| std::thread::available_parallelism().map_or(2, |n| n.get().min(4)))
}

#[pymodule]
fn _native(m: &Bound<'_, PyModule>) -> PyResult<()> {
    let mut builder = tokio::runtime::Builder::new_multi_thread();
    builder
        .worker_threads(runtime_threads())
        .thread_name("lightning-native")
        .enable_all();
    pyo3_async_runtimes::tokio::init(builder);

    let py = m.py();
    m.add("NativeError", py.get_type::<NativeError>())?;
    m.add(
        "NativeUnsupportedError",
        py.get_type::<NativeUnsupportedError>(),
    )?;
    m.add("NativeDatabaseError", py.get_type::<NativeDatabaseError>())?;
    m.add("NativePoolError", py.get_type::<NativePoolError>())?;
    m.add("NativeDecodeError", py.get_type::<NativeDecodeError>())?;
    m.add("NativeTimeoutError", py.get_type::<NativeTimeoutError>())?;

    m.add_function(wrap_pyfunction!(version, m)?)?;
    m.add_function(wrap_pyfunction!(fetch, m)?)?;
    m.add_function(wrap_pyfunction!(fetch_blocking, m)?)?;
    m.add_function(wrap_pyfunction!(configure_pool, m)?)?;
    m.add_function(wrap_pyfunction!(pool_stats, m)?)?;
    m.add_function(wrap_pyfunction!(close_pools, m)?)?;
    m.add_function(wrap_pyfunction!(process_raw_bytes, m)?)?;
    Ok(())
}
